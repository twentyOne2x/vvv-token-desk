"""Reconcile the six-day Base buyback path using the public replay and WETH transfers."""
import csv
import gzip
import io
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

DAYS = (15, 16, 17, 18, 20, 21)
WETH = '0x4200000000000000000000000000000000000006'
FIRST = '0xcdac0d6c6c59727a65f871236188350531885c43'
SECOND = '0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce'
FEES = '0xa283db1adeda9692653ec9c2db135cbf6c2ede62'
TRANSFER = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'


def reconcile(folder):
    # Each public Base log query covers at most 20,000 blocks. Only include bot matches.
    early, late = defaultdict(list), {}
    unmatched = 0
    seen = set()
    with gzip.open(folder / 'base-weth.ndjson.gz', 'rt') as f:
        for line in f:
            start, end, _, _, logs = json.loads(line)
            for log in logs:
                t, wei = int(log['blockTimestamp'], 16), int(log['data'], 16)
                tx = log['transactionHash']
                key = (tx, log['logIndex'])
                topics = [TRANSFER, *('0x' + a[2:].zfill(64) for a in (FIRST, SECOND))]
                if (key in seen or log['removed'] or log['address'] != WETH or log['topics'] != topics
                        or not start <= int(log['blockNumber'], 16) <= end):
                    raise ValueError('Unexpected WETH log')
                seen.add(key)
                if t < 1797552000:
                    early[t // 60 * 60].append(wei)
                else:
                    if tx in late:
                        raise ValueError('Ambiguous WETH input')
                    late[tx] = (t, wei)

    totals = {d: [0] * 6 for d in DAYS}

    def add(t, n, spend, weth, tokens, fee, credit):
        day = datetime.fromtimestamp(t, timezone.utc).day
        totals[day] = [a + b for a, b in zip(totals[day], (n, spend, weth, tokens, fee, credit))]

    with ZipFile(folder / 'VVV-replay.zip') as archive:
        def rows(path):
            data = archive.read(path)
            if path.endswith('.gz'):
                data = gzip.decompress(data)
            return csv.DictReader(io.StringIO(data.decode()))

        marks = {int(datetime.fromisoformat(r['minute'].replace('Z', '+00:00')).timestamp()): float(r['eth_cb'])
                 for r in rows('replay_after_fee_minutes.csv')}
        share = json.loads(archive.read('lp_rebate.json'))['safe_share']
        for r in rows('flow.csv.gz'):
            t, n = int(r['ts']), int(r['count'])
            if not (1797292800 <= t < 1797552000 and n):
                continue
            wei = int(r['weth_wei'])
            amounts = early.get(t, [])
            if len(amounts) == n + 1 and sum(amounts) - wei in amounts:
                amounts.remove(sum(amounts) - wei)
                unmatched += 1
            if len(amounts) != n or sum(amounts) != wei:
                raise ValueError(f'Unmatched pool transfers at {t}')
            usd = wei / 1e18 * marks[t]
            add(t, n, int(r['usdc_micro']) / 1e6, usd, int(r['vvv_wei']) / 1e18 * float(r['spot']),
                usd * .0086, usd * .0086 * share)

        marks = {int(k): v[3] for k, v in json.loads(archive.read('ethCandles.json')).items()}
        now = json.loads(archive.read('current.json'))
        share = now['LPsafe'] / now['LPtotal']
        paid = {tx: value for _, tx, token, sender, to, value in
                json.loads(gzip.decompress(archive.read('freshlogs.gz')))
                if (token, sender, to) == (WETH, SECOND, FEES)}
        for r in rows('fresh.csv.gz'):
            t, tx = int(r['ts']), r['tx']
            if not (1797552000 <= t < 1797638400 or 1797724800 <= t < 1797897600):
                continue
            timestamp, wei = late.pop(tx)
            if timestamp != t or wei * 86 // 10000 != paid[tx]:
                raise ValueError(f'Check WETH amount and fee for {tx}')
            price = next(marks[k] for k in range(t // 60 * 60, t // 60 * 60 - 601, -60) if k in marks)
            fee = paid[tx] / 1e18 * price
            add(t, 1, float(r['usd']), wei / 1e18 * price, float(r['vvv']) * float(r['cb_close']), fee, fee * share)

        if len(seen) != 55508 or unmatched != 1 or len(late) != 2 or sum(v[0] for v in totals.values()) != 55505:
            raise ValueError('Reconcile bot sample and three excluded transfers')
        case = {int(r['day'][-2:]): r for r in rows('six-day.csv')
                if (r['clip'], r['lag'], r['phase']) == ('1000', '1', '0')}
        result = []
        for day, (n, spend, weth, vvv, fee, lp) in totals.items():
            r = case[day]
            if n != int(r['n']) or abs(spend - float(r['usd'])) > .00001 or abs(lp - float(r['lp'])) > .00001:
                raise ValueError(f'Baseline differs on Dec {day}')
            # The replay revalues actual VVV at batch settlement. Keep that timing effect separate.
            extra = float(r['extra_burn_usd'])
            result.append(dict(day=r['day'], purchases=n, usdc=spend, weth_usd=weth, vvv_usd=vvv,
                               first_gap=spend-weth, second_gap=weth-vvv, second_fee=fee, lp_credit=lp,
                               other_lp=fee-lp, second_price_gap=weth-vvv-fee, second_net=weth-vvv-lp,
                               fill_and_timing=spend-vvv-extra, extra_vvv_usd=extra,
                               before_gas=extra-lp, gas=float(r['gas']), net=float(r['net'])))
        return result


def export(folder):
    rows = reconcile(folder)
    with (folder / 'buyback-legs.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    scale = (996252.755001 * 365 / 30) / sum(r['usdc'] for r in rows)
    return {k: sum(r[k] for r in rows) * scale for k in rows[0] if k not in ('day', 'purchases')}


if __name__ == '__main__':
    for name, value in export(Path.cwd()).items():
        print(f'{name:20s} {value:,.2f}')
