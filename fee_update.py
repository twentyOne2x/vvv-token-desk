"""Reproduce the Safe fee comparison offline with python3 safe-fee-replay.py.txt."""
import csv
from decimal import Decimal as D
from pathlib import Path

DATA = Path(__file__).parent
ROUTES = DATA / 'cow-routing.csv'
RECIPIENT = '0x8025bacf968aa82bdfe51b513123b55bfb0060d3'


def replay(data=DATA, routes=ROUTES):
    with routes.open() as stream:
        fills = {r['order_uid']: r for r in csv.DictReader(stream)}
    with (data / 'safe-fee-input.csv').open() as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 2442 or len(fills) != 2442 or {r['uid'] for r in rows} != fills.keys():
        raise ValueError('Fee inputs must cover every Safe fill exactly once')
    changes = [[0, D(0), D(0), D(0)] for _ in range(3)]
    fees = [D(0)] * 3
    improved = 0
    for row in rows:
        fill = fills[row['uid']]
        if row['partner'].lower() != RECIPIENT or D(row['partner_bp']) != 10:
            raise ValueError('Unexpected partner terms')
        net = D(fill['vvv_received'])
        price = D(fill['usdc_spent']) / net
        gross = net + D(row['all_policy_vvv'])
        quote = D(row['net_quote_vvv'])
        gain = max(D(0), gross - D(row['ref_vvv']))
        improved += int(gain > 0)
        cap = gross * D('.0098')
        pi = min(gain / 2, cap)
        volume = (gross - pi) * D('.0002')
        partner = (gross - pi - volume) * D('.001')
        for j, (field, amount) in enumerate(zip(('pi_vvv', 'volume_vvv', 'partner_vvv'), (pi, volume, partner))):
            if abs(D(row[field]) - amount) > D('1e-12'):
                raise ValueError('Fee mismatch for ' + row['uid'])
            fees[j] += D(row[field]) * price
        for result, share in zip(changes, (None, D('.5'), D('.6'))):
            after = net if share is None else (gross - min(gain * share, cap)) * D('.9998')
            result[0] += int(after > quote)
            result[1] += after - net
            result[2] += (after - net) * price
            result[3] += (after - quote) * price
    with (data / 'safe-fee-comparison.csv').open() as stream:
        recorded = list(csv.reader(stream))[1:]
    expected = [[D(x) for x in row[1:]] for row in recorded]
    actual = [[bp, 2, share, hits, round(extra, 6), round(usd, 2), round(usd*365/30, 2), round(gap, 2)]
              for (hits, extra, usd, gap), bp, share in zip(changes, (10, 0, 0), (50, 50, 60))]
    if expected != actual or improved != 1178 or [r[3] for r in actual] != [12, 410, 325]:
        raise ValueError('Reconcile fee comparison before publishing')
    return fees, actual


def fee_section(out: Path) -> str:
    root = Path(__file__).parent / 'research'
    data = root / 'safe-fees-20261222'
    fees, cases = replay(data, root / 'cow-routing-20261222' / 'cow-routing.csv')
    _publish_spot_check(data, out / 'data')
    script = Path(__file__).read_text().split('def fee_section(', 1)[0]
    (out / 'data' / 'safe-fee-replay.py.txt').write_text(script + 'print(replay())\n')
    for name in ('safe-fee-input.csv', 'safe-fee-comparison.csv'):
        (out / 'data' / name).write_bytes((data / name).read_bytes())
    panels = []
    for label, (_, _, share, wins, vvv, usd, annual, gap) in zip(
            ('Observed · 10 bp', 'No partner fee', 'No partner fee'), cases):
        panels.append(f"""<article><h3>{label}</h3>
<p>{share}% improvement fee, capped</p>
<b>{wins} of 2,442</b> beat the adjusted quote
<dl><div><dt>Vs. quotes</dt><dd>−${-gap:,.2f}</dd></div>
<div><dt>Extra VVV</dt><dd>{vvv:,.4f}</dd></div>
<div><dt>Extra VVV value · 30 days</dt><dd>${usd:,.2f}</dd></div>
<div><dt>Annualized VVV value</dt><dd>${annual:,.0f}</dd></div></dl></article>""")
    return f"""
<style>
#safe-fees{{border-top:1px solid #8595a655;margin:2rem 0;padding-top:1.6rem;scroll-margin:12px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}}
#safe-fees h2{{border:0;font-size:clamp(1.55rem,4vw,2rem);line-height:1.18;margin:.4rem 0}}
#safe-fees .fee-label{{font-size:.77em;letter-spacing:.065em;text-transform:uppercase;font-weight:600}}
#safe-fees .fee-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,245px),1fr));gap:10px;font-size:.92em}}
#safe-fees article{{border:1px solid #8595a666;border-radius:12px;padding:14px}}
#safe-fees article:nth-child(2){{background:#16836610;border-color:#168366}}
#safe-fees article h3,#safe-fees dl{{margin:0}}
#safe-fees article p{{margin:0 0 .7rem}}
#safe-fees article b{{display:block;font-size:1.45rem;line-height:1.2}}
#safe-fees dl div{{display:flex;justify-content:space-between;gap:8px;border-top:1px solid #8595a655;padding:.3rem 0}}
#safe-fees dl{{margin-top:.7rem}}
#safe-fees dd{{margin:0;font-weight:600}}
#safe-fees summary{{cursor:pointer;font-weight:600;padding:.5rem 0}}
</style>
<section id="safe-fees" aria-labelledby="fee-title">
<div class="fee-label">Safe buybacks · Nov 22 – Dec 22, 2026 UTC</div>
<h2 id="fee-title">The Safe App charged 21.70 VVV in partner fees</h2>
<p>Venice’s Safe bought VVV with USDC in scheduled slices (TWAP) through the CoW Swap Safe App. The app added a <b>10 bp (0.10%) partner fee</b> on top of CoW’s protocol fees. A direct integration can omit it. An in-app switch remains unverified.</p>
<p>The fee cost <b>${fees[2]:,.2f}</b> across <a href="#cow-routing">2,442 fills</a>. Removing it while keeping gross fills and quotes fixed adds <b>$6,384–$6,522 a year in VVV value</b> before new costs, depending on CoW’s improvement share. The <a href="#batch-fee">new batch comparison</a> covers a separate bot.</p>
<p class="nt">A separate <a href="/data/safe-app-orders.csv" download>spot check of five fulfilled orders (CSV)</a> created Dec 22 from 13:51 to 14:50 UTC confirmed the same app, TWAP and 10 bp fee. All five fall outside the 30-day totals.</p>
<div class="fee-grid">{''.join(panels)}</div>
<p class="nt">All cases retain CoW’s 2 bp volume fee. Annual figures value extra VVV at each fill price and scale by 365/30. At a 50% improvement share without the partner fee, 410 fills beat their quotes and the aggregate shortfall was $159.62. Keep this separate from the <a href="#replay">$4 bot simulation</a>.</p>
<h3>How the fees used up the improvement</h3>
<p>Before these fees, 1,178 fills improved on CoW’s reference. Those positive differences were worth ${2*fees[0]:,.2f}. CoW took half (${fees[0]:,.2f}). The protocol volume fee cost ${fees[1]:,.2f} across all fills, followed by the app’s ${fees[2]:,.2f} partner fee. Together the three charges totaled <b>${sum(fees):,.2f}</b>. Fills that missed their quotes also contribute to the overall shortfall.</p>
<p>The 60% case uses the share in a <a href="https://api.cow.fi/base/api/v1/orders/0x0a27bf2303c79348a8d3762bc11c6654713322092348118a064514ea3164b6812849db9f3447954e1f80fadce51400cc96a582036b264a76">different wallet’s TWAP order</a> without a partner fee. That single example cannot predict which policy Venice would get. In this case 325 fills beat the adjusted quote.</p>
<h3>The designated fee recipient</h3>
<p>Every order in this sample named <a href="https://basescan.org/address/{RECIPIENT}">0x8025…60D3</a> as the partner recipient. The <a href="https://github.com/cowprotocol/cowswap/blob/14ba5efb682dc8784af45a959fe73d8386f6c266/apps/cowswap-frontend/src/modules/volumeFee/state/safeAppFeeAtom.ts">CoW Swap Safe App code</a> sets that address and a 10 bp rate for pairs like USDC/VVV. See an <a href="https://api.cow.fi/base/api/v1/orders/0xa9ad5f9be35918e36bfc6216894a4d1233855925b6c128d00a13a7ee25034ecd35fb3b67c57849bf57eb24b061eef0b5e560dc576b2a64f8">actual Safe order</a>.</p>
<p><a href="https://help.safe.global/articles/9969629388-how-does-the-widget-fee-work-for-native-swaps">Safe describes revenue sharing</a> with the Safe Foundation for its native swap widget. The orders here used the separate CoW Swap Safe App. The order data show Venice using CoW and identify the configured recipient. They do not establish the final distribution, common ownership or any special revenue agreement with Venice.</p>
<h3>Test the integration before switching</h3>
<p>Compare the current app against <a href="https://docs.cow.fi/governance/fees/partner-fee">direct CoW orders without a partner fee</a>. Keep the same Safe, approval threshold, order size, schedule and minimum output. Check the quoted fees and signed limits first. Compare net VVV per USDC, settlement time, expired orders and retry costs. A worse fill can erase the fee saving. Switch only if the measured gain covers engineering and monitoring.</p>
<details><summary>Reproduce the fee comparison</summary>
<p>Join the fee inputs to the routing CSV by order ID. Add recorded policy fees back to VVV received. Measure improvement above the higher of the signed minimum and the fee-adjusted protocol quote, with a floor of zero. Cap the improvement charge at 0.98% of gross output. Apply the 2 bp volume charge to the remainder, then the 10 bp partner charge only in the observed case.</p>
<p>Count a win only when final VVV exceeds the adjusted protocol quote. The quote can differ from what a trader saw on screen. Multiply token differences by each fill’s USDC spent divided by its VVV received. No new orders were placed.</p>
<p><a href="/data/safe-fee-comparison.csv" download>Results CSV</a> · <a href="/data/safe-fee-input.csv" download>Fee inputs CSV</a> · <a href="/data/cow-routing.csv" download>Routing CSV</a> · <a href="/data/safe-fee-replay.py.txt" download>Python calculation</a></p>
<p>Save the three CSV files beside the script. Run <code>python3 safe-fee-replay.py.txt</code> to check all three rows and print fees in dollars, followed by the comparison in CSV column order.</p>
</details></section>
"""


def _publish_spot_check(data, destination):
    import hashlib
    import io
    name = 'safe-app-orders.csv'
    raw = (data / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != '056e6144abdb3447e0fa668639f9f9b52ae78f4c1f6ce519c6eb3aa0e939acfb':
        raise ValueError('Reconcile the five public order records')
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    if len(rows) != 5 or len({r['uid'] for r in rows}) != 5:
        raise ValueError('Expected five distinct later Safe orders')
    for r in rows:
        if not ('2026-12-22T13:51' <= r['created_utc'] < '2026-12-22T14:51'
                and r['status'] == 'fulfilled' and r['appCode'] == 'CoW Swap-SafeApp'
                and r['orderClass'] == 'twap' and r['partner_volumeBps'] == '10'
                and r['partner_recipient'] == RECIPIENT
                and r['owner'] == '0x35fb3b67c57849bf57eb24b061eef0b5e560dc57'
                and r['sellToken'] == '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913'
                and r['buyToken'] == '0xacfe6019ed1a7dc6f7b508c02d1b04ec88cc21bf'
                and int(r['sold_usdc_micro']) > 0 and int(r['received_vvv_wei']) > 0
                and r['uid'][66:106] == r['owner'][2:]
                and r['url'] == 'https://api.cow.fi/base/api/v1/orders/' + r['uid']):
            raise ValueError('Unexpected Safe order metadata')
    (destination / name).write_bytes(raw)


if __name__ == '__main__':
    root = Path(__file__).parent / 'research'
    print(replay(root / 'safe-fees-20261222', root / 'cow-routing-20261222' / 'cow-routing.csv'))
