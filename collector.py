"""VVV token desk: live collector. Read-only, public endpoints, no keys, Python stdlib + curl.

Every minute: new VVV transfers and staking events on Base, futures open interest and funding.
Every five minutes: contract state, labelled wallet balances, order-book depth by venue, Morpho loans.
Writes site/data/live.json atomically. State survives restarts in state/collector.json.

usage: python3 -I collector.py <desk dir> [--once]
stop:  kill $(cat <desk dir>/state/collector.pid)
"""
import sys, json, os, time, subprocess, collections
from pathlib import Path

DESK = Path(sys.argv[1]).resolve()
ONCE = '--once' in sys.argv
SITE = DESK / 'site' / 'data'; STATE = DESK / 'state'
SITE.mkdir(parents=True, exist_ok=True); STATE.mkdir(parents=True, exist_ok=True)

V = '0xacfe6019ed1a7dc6f7b508c02d1b04ec88cc21bf'
S = '0x321b7ff75154472b18edb199033ff4d116f340ff'
D = '0xf4d97f2da56e8c3098f3a8d538db630a2606a024'
Z = '0x' + '0' * 40
T_TRANSFER = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
EV = {'0x9e71bc8eea02a63969f509818f2dafb9254532904319f9dbda79b67bd34a5f3d': 'staked',
      '0xc606a9f55fc42cd3159fcfc8ddcd749dd21c4574cca0b68a5a65d5f984b6c42c': 'unstake_req',
      '0xc819022d26707b1e41f61d9adc9481024e27272d949e34a1dfec4d7abf168a33': 'unstake_fin',
      '0xd8138f8a3f377c5259ca548e70e4c2de94f129f5a11036a15b69513cba2b426a': 'claimed',
      '0xd081a649ef2f9530490e16b4ff4d6e1f46460e01107d1ecf7c576cca3cf9d357': 'diem_mint',
      '0x77e8c1608e07b1a4395fc907407d6244a50b86eead919f3ee61d8ce99e204bd6': 'diem_burn'}
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
BUCKET = 300                      # seconds
KEEP = 7 * 86400                  # keep a week of buckets
BACKFILL_BLOCKS = 432000          # about 24 hours at 0.2 s blocks
LARGE = 2000.0                    # VVV; transfers at or above this are listed
FIELDS = ['cex_in', 'cex_out', 'dex_in', 'dex_out', 'staked', 'unstake_req', 'unstake_fin', 'claimed', 'burned',
          'vested', 'venice_out', 'venice_in', 'lend_in', 'lend_out', 'diem_mint', 'diem_burn', 'diem_lock', 'diem_unlock',
          'n', 'volume', 'labelled']

LABELS = json.load(open(DESK / 'labels.json'))
cat = lambda a: LABELS.get(a, {}).get('cat')
name = lambda a: LABELS.get(a, {}).get('name')
exch = lambda a: (name(a) or '').split(':')[0].split(' Dep')[0].rstrip(' 0123456789') if cat(a) == 'cex' else None


def curl(url, data=None, timeout=25):
    cmd = ['curl', '-fsS', '--compressed', '--max-time', str(timeout), '--max-filesize', '30000000', '-A', UA, url]
    if data is not None: cmd += ['-H', 'Content-Type: application/json', '--data', data]
    return json.loads(subprocess.check_output(cmd, stderr=subprocess.DEVNULL))


def rpc(rows, host='base.gateway.tenderly.co', tries=5):
    q = [dict(id=i + 1, jsonrpc='2.0', method=m, params=p) for i, (m, p) in enumerate(rows)]
    for j in range(tries):
        try:
            a = sorted(curl('https://' + host, json.dumps(q), 30), key=lambda x: x['id'])
            assert len(a) == len(q) and all('result' in x for x in a), str(a[-1])[:160]
            return [x['result'] for x in a]
        except Exception:
            if j == tries - 1: raise
            time.sleep(2 ** (j + 1))


def load_state():
    p = STATE / 'collector.json'
    if p.exists():
        s = json.load(open(p)); s['buckets'] = {int(k): v for k, v in s['buckets'].items()}
        s.setdefault('bots', []); s.setdefault('actors', {})
        for a in s['bots']: LABELS.setdefault(a, dict(name='Pass-through bot or router (auto-detected)', cat='dex', src='collector: gross flow far above net'))
        return s
    return dict(last_block=0, buckets={}, large=[], perps=[], chain_series=[], addr_vol={}, exch={}, errors=[], bots=[], actors={})


def save_json(path, obj):
    tmp = path.with_suffix('.tmp'); tmp.write_text(json.dumps(obj, separators=(',', ':'))); os.replace(tmp, path)


def bucket(st, ts):
    k = ts - ts % BUCKET
    b = st['buckets'].get(k)
    if b is None: b = st['buckets'][k] = dict.fromkeys(FIELDS, 0.0)
    return b


def note_error(st, where, e):
    st['errors'] = (st['errors'] + [[int(time.time()), where, str(e)[:140]]])[-30:]


ACT = ['sold_dex', 'bought_dex', 'to_cex', 'from_cex', 'vested', 'claimed', 'unstaked', 'staked']


def actor(st, a, ts, field, amt):
    d = st['actors'].setdefault(a, {}); r = d.setdefault(str(ts - ts % 86400), [0.0] * len(ACT)); r[ACT.index(field)] += amt


def ingest(st, logs):
    """Classify one batch of logs. Transfers are netted per transaction first, because routers and arbitrage bots pass the
    same tokens through several pools in one transaction; only each address's net change counts as a flow. Pools, routers and
    auto-detected pass-through bots form one group, so liquidity moved between them is not counted as buying or selling."""
    txs = collections.OrderedDict()
    for l in logs:
        ts = int(l['blockTimestamp'], 16); adr = l['address'].lower(); t0 = l['topics'][0]
        if adr == S and t0 in EV:
            b = bucket(st, ts); k = EV[t0]; data = l['data'][2:]; a = int(data[:64], 16) / 1e18
            if k in ('diem_mint', 'diem_burn'):
                b['diem_lock' if k == 'diem_mint' else 'diem_unlock'] += a      # sVVV locked or released
                b[k] += int(data[64:128], 16) / 1e18                             # DIEM minted or burned
            else:
                b[k] += a
                if len(l['topics']) > 1 and k in ('staked', 'unstake_fin', 'claimed'):
                    actor(st, '0x' + l['topics'][1][-40:], ts, {'staked': 'staked', 'unstake_fin': 'unstaked', 'claimed': 'claimed'}[k], a)
            continue
        if adr != V or t0 != T_TRANSFER or len(l['topics']) < 3: continue
        amt = int(l['data'], 16) / 1e18
        if amt <= 0: continue                                                    # zero-value address-poisoning spam
        f = '0x' + l['topics'][1][-40:]; t = '0x' + l['topics'][2][-40:]
        d = txs.setdefault(l['transactionHash'], [ts, collections.defaultdict(float)])[1]
        d[f] -= amt; d[t] += amt
    for tx, (ts, d) in txs.items():
        b = bucket(st, ts); b['n'] += 1
        grp = collections.defaultdict(float); rest = {}                          # net change per group; unlabelled wallets kept apart
        for a, v in d.items():
            c = cat(a)
            if c: grp[('cex', exch(a)) if c == 'cex' else (c, None)] += v
            elif abs(v) > 1e-9: rest[a] = v
            if a not in LABELS and abs(v) > 1e-9:
                x = st['addr_vol'].setdefault(a, [0.0, 0, ts, 0.0]); x[0] += abs(v); x[1] += 1; x[2] = ts; x[3] += v
        grp = {k: v for k, v in grp.items() if abs(v) > 1e-9}
        vol = (sum(abs(v) for v in grp.values()) + sum(abs(v) for v in rest.values())) / 2
        if vol < 1e-9: continue
        b['volume'] += vol; b['labelled'] += min(vol, sum(abs(v) for v in grp.values()))
        out = -sum(v for v in rest.values() if v < 0); inn = sum(v for v in rest.values() if v > 0)
        kinds = []
        for (c, nm), v in grp.items():
            if c == 'cex':
                b['cex_in' if v > 0 else 'cex_out'] += abs(v); kinds.append((abs(v), ('to ' if v > 0 else 'from ') + nm))
                e = st['exch'].setdefault(nm, {}); h = str(ts - ts % 3600); e[h] = e.get(h, 0) + v
            elif c == 'dex': b['dex_in' if v > 0 else 'dex_out'] += abs(v); kinds.append((abs(v), 'sold on DEX' if v > 0 else 'bought on DEX'))
            elif c == 'burn' and v > 0: b['burned'] += v; kinds.append((v * 1e6, 'burn'))
            elif c == 'vesting' and v < 0: b['vested'] -= v; kinds.append((-v, 'vesting release'))
            elif c == 'venice': b['venice_in' if v > 0 else 'venice_out'] += abs(v); kinds.append((abs(v) * 1e6, 'Venice wallet ' + ('in' if v > 0 else 'out')))
            elif c == 'lending': b['lend_in' if v > 0 else 'lend_out'] += abs(v); kinds.append((abs(v), 'posted as collateral' if v > 0 else 'collateral withdrawn'))
            elif c == 'staking': kinds.append((abs(v) / 10, 'stake' if v > 0 else 'unstake or claim'))
            # who was on the other side: share the group's change among the unlabelled wallets that moved the other way
            field = {('cex', 1): 'to_cex', ('cex', -1): 'from_cex', ('dex', 1): 'sold_dex', ('dex', -1): 'bought_dex', ('vesting', -1): 'vested'}.get((c, 1 if v > 0 else -1))
            if field:
                side = {a: abs(x) for a, x in rest.items() if (x < 0) == (v > 0)}; tot = sum(side.values())
                for a, x in side.items(): actor(st, a, ts, field, min(abs(v), tot) * x / tot)
        if vol >= LARGE:
            snd = min(d, key=d.get); rcv = max(d, key=d.get)
            if not (cat(snd) == 'dex' and cat(rcv) == 'dex'):
                st['large'].append([ts, snd, rcv, round(vol, 2), tx, max(kinds)[1] if kinds else 'wallet to wallet'])


def detect_bots(st):
    """An unlabelled address that moves far more than it keeps is market plumbing (router, liquidity manager, arbitrage bot)."""
    new = [a for a, v in st['addr_vol'].items() if a not in LABELS and v[1] >= 40 and v[0] >= 100000 and abs(v[3]) / v[0] < 0.03]
    for a in new:
        LABELS[a] = dict(name='Pass-through bot or router (auto-detected)', cat='dex', src='collector: gross flow far above net'); st['bots'].append(a)
        st['addr_vol'].pop(a, None); st['actors'].pop(a, None)
    return new


def poll_chain(st):
    head = int(rpc([('eth_blockNumber', [])])[0], 16)
    if not st['last_block']: st['last_block'] = head - BACKFILL_BLOCKS
    a = st['last_block'] + 1; n = 0
    while a <= head:
        b = min(a + 9999, head)
        r = rpc([('eth_getLogs', [dict(address=V, fromBlock=hex(a), toBlock=hex(b), topics=[T_TRANSFER])]),
                 ('eth_getLogs', [dict(address=S, fromBlock=hex(a), toBlock=hex(b), topics=[list(EV)])])])
        ingest(st, r[0] + r[1]); st['last_block'] = b; a = b + 1; n += 1
        if n % 10 == 0: save_state(st)
        if b < head: time.sleep(0.25)
    return head


def poll_perps(st):
    row = dict(t=int(time.time())); ven = {}
    try:
        p = curl('https://fapi.binance.com/fapi/v1/premiumIndex?symbol=VVVUSDT'); o = curl('https://fapi.binance.com/fapi/v1/openInterest?symbol=VVVUSDT')
        k = curl('https://fapi.binance.com/fapi/v1/ticker/24hr?symbol=VVVUSDT')
        px = float(p['markPrice']); ven['Binance'] = dict(price=px, oi=float(o['openInterest']) * px, funding=float(p['lastFundingRate']), vol24=float(k['quoteVolume']), index=float(p['indexPrice']))
    except Exception as e: note_error(st, 'binance', e)
    try:
        x = curl('https://api.bybit.com/v5/market/tickers?category=linear&symbol=VVVUSDT')['result']['list'][0]
        # 18 Dec 2026: Bybit's openInterest counts both sides (exactly 2.000 times singleOpenInterest in 16,531 hours, MS-8 and its
        # verifier); Binance, OKX and Gate report one side, so use the single value.
        ven['Bybit'] = dict(price=float(x['markPrice']), oi=float(x.get('singleOpenInterestValue') or float(x['openInterestValue']) / 2), funding=float(x['fundingRate']), vol24=float(x['turnover24h']))
    except Exception as e: note_error(st, 'bybit', e)
    try:
        o = curl('https://www.okx.com/api/v5/public/open-interest?instType=SWAP&instId=VVV-USDT-SWAP')['data'][0]
        f = curl('https://www.okx.com/api/v5/public/funding-rate?instId=VVV-USDT-SWAP')['data'][0]
        k = curl('https://www.okx.com/api/v5/market/ticker?instId=VVV-USDT-SWAP')['data'][0]
        ven['OKX'] = dict(price=float(k['last']), oi=float(o['oiUsd']), funding=float(f['fundingRate']), vol24=float(k['volCcy24h']) * float(k['last']))
    except Exception as e: note_error(st, 'okx', e)
    try:
        m, c = curl('https://api.hyperliquid.xyz/info', json.dumps(dict(type='metaAndAssetCtxs')))
        x = next(cx for u, cx in zip(m['universe'], c) if u['name'] == 'VVV')
        ven['Hyperliquid'] = dict(price=float(x['markPx']), oi=float(x['openInterest']) * float(x['markPx']), funding=float(x['funding']) * 8, vol24=float(x['dayNtlVlm']))
    except Exception as e: note_error(st, 'hyperliquid', e)
    try:
        s = curl('https://api.exchange.coinbase.com/products/VVV-USD/ticker'); ven['Coinbase spot'] = dict(price=float(s['price']))
    except Exception as e: note_error(st, 'coinbase', e)
    if not ven: return
    row['venues'] = ven
    row['price'] = ven.get('Coinbase spot', ven.get('Binance', next(iter(ven.values()))))['price']
    row['oi'] = sum(v.get('oi', 0) for v in ven.values())
    st['perps'] = (st['perps'] + [row])[-2880:]
    st['perp_now'] = row
    poll_long_short(st, row['t'])


def poll_long_short(st, now):
    # Show longs against shorts and alert on a one-sided build-up. Open interest itself is always
    # equal longs and shorts, so these are the venues' published account ratios: the share of accounts (Binance
    # top traders: of their positions) that are net long. 5 minute periods, read at most every 5 minutes.
    last = (st.get('ls') or {}).get('t', 0)
    if now - last < 290: return
    v = {}
    try:
        a = curl('https://fapi.binance.com/futures/data/globalLongShortAccountRatio?symbol=VVVUSDT&period=5m&limit=1')[-1]
        t = curl('https://fapi.binance.com/futures/data/topLongShortPositionRatio?symbol=VVVUSDT&period=5m&limit=1')[-1]
        v['Binance'] = dict(acct=float(a['longAccount']), top=float(t['longAccount']), at=int(a['timestamp']) // 1000)
    except Exception as e: note_error(st, 'binance_ls', e)
    try:
        x = curl('https://api.bybit.com/v5/market/account-ratio?category=linear&symbol=VVVUSDT&period=5min&limit=1')['result']['list'][0]
        v['Bybit'] = dict(acct=float(x['buyRatio']), at=int(x['timestamp']) // 1000)
    except Exception as e: note_error(st, 'bybit_ls', e)
    try:
        x = curl('https://www.okx.com/api/v5/rubik/stat/contracts/long-short-account-ratio-contract?instId=VVV-USDT-SWAP&period=5m&limit=1')['data'][0]
        r = float(x[1]); v['OKX'] = dict(acct=r / (1 + r), at=int(x[0]) // 1000)  # OKX gives long accounts / short accounts
    except Exception as e: note_error(st, 'okx_ls', e)
    if not v: return
    st['ls'] = dict(t=now, venues=v)
    st['ls_hist'] = (st.get('ls_hist', []) + [[now] + [round(v.get(k, {}).get('acct', 0), 4) for k in ('Binance', 'Bybit', 'OKX')] + [round(v.get('Binance', {}).get('top', 0), 4)]])[-2016:]


def call(to, data, block='latest'): return ('eth_call', [{'to': to, 'data': data}, block])
bal = lambda tok, a: call(tok, '0x70a08231' + a[2:].zfill(64))


def poll_slow(st):
    now = int(time.time())
    try:
        watch = [a for a, v in LABELS.items() if v['cat'] in ('cex', 'venice', 'lending', 'vesting', 'mm')]
        calls = [call(S, '0x18160ddd'), call(V, '0x18160ddd'), bal(V, Z), call(S, '0x25bef746'), call(D, '0x18160ddd'), call(S, '0xa80152d6'),
                 bal(V, S), bal(S, '0x2d8cb8dc596dad0e1e34e2042e7ae6df93b11524')] + [bal(V, a) for a in watch]
        r = []
        for i in range(0, len(calls), 8): r += rpc(calls[i:i + 8], 'mainnet.base.org'); time.sleep(0.3)
        n = [int(x, 16) for x in r]
        ch = dict(t=now, staked=n[0] / 1e18, supply=n[1] / 1e18, burned=n[2] / 1e18, locked=n[3] / 1e18, diem=n[4] / 1e18,
                  rate_per_year=n[5] * 31536000 / 1e18, staking_contract_vvv=n[6] / 1e18, venice_staked=n[7] / 1e18,
                  wallets={a: n[8 + i] / 1e18 for i, a in enumerate(watch)})
        ch['exchanges_total'] = sum(v for a, v in ch['wallets'].items() if cat(a) == 'cex')
        st['chain'] = ch
        st['chain_series'] = (st['chain_series'] + [[now, ch['staked'], ch['exchanges_total'], ch['burned'], ch['diem'], ch['wallets'].get('0xbbbbbbbbbb9cc5e90e3b3af64bdaf62c37eeffcb', 0), ch['locked']]])[-2100:]
    except Exception as e: note_error(st, 'chain state', e)
    try:
        d = curl('https://api.coingecko.com/api/v3/coins/venice-token/tickers?depth=true&order=volume_desc')['tickers']
        dex = lambda nm: any(k in nm for k in ('Aero', 'Uniswap', 'Curve', 'Pancake', 'THORChain', 'Nami'))
        agg = {}
        for t in d:
            nm = t['market']['name']; a = agg.setdefault(nm, dict(name=nm, type='DEX' if dex(nm) else 'CEX', vol=0, up=0, dn=0))
            a['vol'] += t['converted_volume']['usd'] or 0; a['up'] += t.get('cost_to_move_up_usd') or 0; a['dn'] += t.get('cost_to_move_down_usd') or 0
        st['book'] = dict(t=now, venues=sorted(agg.values(), key=lambda x: -x['vol']))
    except Exception as e: note_error(st, 'coingecko tickers', e)
    try:
        c = curl('https://api.coingecko.com/api/v3/coins/venice-token?localization=false&tickers=false&community_data=false&developer_data=false')['market_data']
        st['market'] = dict(t=now, price=c['current_price']['usd'], mcap=c['market_cap']['usd'], fdv=c['fully_diluted_valuation']['usd'], circ=c['circulating_supply'],
                            total=c['total_supply'], vol24=c['total_volume']['usd'], ch24=c['price_change_percentage_24h'], ch7=c['price_change_percentage_7d'], ath=c['ath']['usd'])
    except Exception as e: note_error(st, 'coingecko market', e)
    try:
        q = '{ markets(first:50, where:{chainId_in:[8453], collateralAssetAddress_in:["0xacfE6019Ed1A7Dc6f7B508C02d1b04ec88cC21bf"]}){ items { marketId lltv loanAsset { symbol } state { collateralAssets collateralAssetsUsd borrowAssetsUsd supplyAssetsUsd utilization borrowApy } } } }'
        ms = [m for m in curl('https://api.morpho.org/graphql', json.dumps(dict(query=q)))['data']['markets']['items'] if (m['state']['collateralAssetsUsd'] or 0) > 1000]
        ids = json.dumps([m['marketId'] for m in ms])
        q2 = '{ marketPositions(first:100, orderBy: BorrowShares, orderDirection: Desc, where:{chainId_in:[8453], marketUniqueKey_in:%s}){ items { user { address } market { marketId } healthFactor state { collateral borrowAssetsUsd } } } }' % ids
        ps = curl('https://api.morpho.org/graphql', json.dumps(dict(query=q2)))['data']['marketPositions']['items']
        lltv = {m['marketId']: int(m['lltv']) / 1e18 for m in ms}; loan = {m['marketId']: m['loanAsset']['symbol'] for m in ms}
        pos = []
        for p in ps:
            c = int(p['state']['collateral'] or 0) / 1e18; b = p['state']['borrowAssetsUsd'] or 0
            if c > 0: pos.append(dict(addr=p['user']['address'].lower(), vvv=c, borrowed=b, loan=loan[p['market']['marketId']], health=p['healthFactor'], liq=b / (c * lltv[p['market']['marketId']])))
        st['morpho'] = dict(t=now, markets=[dict(loan=m['loanAsset']['symbol'], lltv=lltv[m['marketId']], vvv=int(m['state']['collateralAssets']) / 1e18, collateral_usd=m['state']['collateralAssetsUsd'],
                                                  borrowed=m['state']['borrowAssetsUsd'], supplied=m['state']['supplyAssetsUsd'], util=m['state']['utilization'], apy=m['state']['borrowApy']) for m in ms],
                            positions=sorted(pos, key=lambda x: -x['vvv']))
    except Exception as e: note_error(st, 'morpho', e)


def prune(st):
    cut = int(time.time()) - KEEP
    st['buckets'] = {k: v for k, v in st['buckets'].items() if k >= cut}
    st['large'] = sorted([x for x in st['large'] if x[0] >= cut], key=lambda x: -x[0])[:4000]
    st['addr_vol'] = dict(sorted(((a, v) for a, v in st['addr_vol'].items() if v[2] >= cut), key=lambda x: -x[1][0])[:3000])
    for e in st['exch'].values():
        for k in [k for k in e if int(k) < cut]: del e[k]
    for a in list(st['actors']):
        d = st['actors'][a]
        for k in [k for k in d if int(k) < cut - 86400]: del d[k]
        if not d: del st['actors'][a]


def save_state(st):
    save_json(STATE / 'collector.json', st)


def publish(st, head):
    now = int(time.time()); day = now - 86400
    ks = sorted(st['buckets'])
    large = sorted([x for x in st['large'] if x[0] >= day], key=lambda x: -x[3])[:60]
    unl = sorted(((a, v) for a, v in st['addr_vol'].items() if v[2] >= day and a not in LABELS), key=lambda x: -x[1][0])[:15]
    today = now - now % 86400; acts = []
    for a, dd in st['actors'].items():
        if a in LABELS: continue
        r = [sum(dd.get(str(k), [0] * len(ACT))[i] for k in (today, today - 86400)) for i in range(len(ACT))]
        net = r[0] + r[2] - r[1] - r[3]                                          # sold on DEX + sent to exchange - bought - withdrawn
        if abs(net) >= 200 or r[4] >= 200: acts.append(dict(addr=a, net=round(net, 1), **{f: round(r[i], 1) for i, f in enumerate(ACT)}))
    sellers = sorted([x for x in acts if x['net'] > 0], key=lambda x: -x['net'])[:30]
    buyers = sorted([x for x in acts if x['net'] < 0], key=lambda x: x['net'])[:30]
    vest = sorted([x for x in acts if x['vested'] > 0], key=lambda x: -x['vested'])[:15]
    ex24 = []
    for nm, e in st['exch'].items():
        net = sum(v for k, v in e.items() if int(k) >= day)
        ex24.append(dict(name=nm, net=net))
    live = dict(updated=now, head_block=head, bucket_s=BUCKET, fields=FIELDS,
                buckets=[[k] + [round(st['buckets'][k][f], 3) for f in FIELDS] for k in ks],
                first_bucket=ks[0] if ks else None,
                large=[dict(t=x[0], frm=x[1], to=x[2], amt=x[3], tx=x[4], kind=x[5], frm_label=name(x[1]), to_label=name(x[2])) for x in large],
                unlabelled=[dict(addr=a, vol=round(v[0]), n=v[1], net=round(v[3])) for a, v in unl],
                sellers=sellers, buyers=buyers, vest_recipients=vest, bots=len(st['bots']),
                n_sellers=sum(1 for x in acts if x['net'] > 0), n_buyers=sum(1 for x in acts if x['net'] < 0),
                exchanges_24h=sorted(ex24, key=lambda x: -abs(x['net'])),
                perp_now=st.get('perp_now'), ls=st.get('ls'), ls_hist=st.get('ls_hist', []), perps=[[r['t'], r['price'], round(r['oi'])] + [round(r['venues'].get(v, {}).get('oi', 0)) for v in ('Binance', 'Bybit', 'OKX', 'Hyperliquid')] for r in st['perps']],
                chain=st.get('chain'), chain_series=st['chain_series'], book=st.get('book'), market=st.get('market'), morpho=st.get('morpho'),
                labels={a: v['name'] for a, v in LABELS.items()}, errors=st['errors'][-8:])
    save_json(SITE / 'live.json', live)


def main():
    (STATE / 'collector.pid').write_text(str(os.getpid()))
    st = load_state(); tick = 0; head = st['last_block']
    if not st['last_block']:                                                     # first run: one pass to find the plumbing, then the real pass
        try:
            poll_chain(st); found = detect_bots(st); bots = st['bots']
            st = dict(last_block=0, buckets={}, large=[], perps=[], chain_series=[], addr_vol={}, exch={}, errors=[], bots=bots, actors={})
            print('first pass found', len(found), 'pass-through addresses', flush=True)
        except Exception as e: note_error(st, 'first pass', e)
    while True:
        t0 = time.time()
        try: head = poll_chain(st)
        except Exception as e: note_error(st, 'chain logs', e)
        if tick % 5 == 0: detect_bots(st)
        poll_perps(st)
        if tick % 5 == 0: poll_slow(st)
        prune(st); save_state(st); publish(st, head)
        tick += 1
        if ONCE: break
        time.sleep(max(5, 60 - (time.time() - t0)))


if __name__ == '__main__':
    main()
