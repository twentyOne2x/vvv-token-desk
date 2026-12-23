"""MS-1 shared depth definitions: venue parsers, band sums, Base pool reads and pool walks.

Canonical definition (MS-1):
  depth(venue, side, band) = USD notional of resting liquidity priced within band b of that venue's own mid.
  bid side: levels with price >= mid*(1-b); ask side: levels with price <= mid*(1+b); notional = price*size.
  mid = (best bid + best ask)/2 of the same response. Quote currency converted to USD at the same snapshot.
  Base pools: quote tokens the pool pays out (bid) or takes in (ask) to move its own marginal VVV price by b,
  gross of the LP fee, walked tick by tick (concentrated pools) or from reserves (x*y=k pools), one pinned block.
"""
import json, math, time, urllib.request

BANDS = [0.005, 0.01, 0.02, 0.05, 0.10, 0.20]
UA = 'token desk for VVV (read-only)'
VVV = '0xacfe6019ed1a7dc6f7b508c02d1b04ec88cc21bf'
WETH = '0x4200000000000000000000000000000000000006'
USDC = '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913'
DIEM = '0xf4d97f2da56e8c3098f3a8d538db630a2606a024'
CBBTC = '0xcbb7c0000ab88b473b1f5afd9ef808440eed33bf'
USDT = '0xfde4c96c8593536e31f229ea8f37b2ada2699bb2'
QUOTE_SYM = {WETH: 'WETH', USDC: 'USDC', DIEM: 'DIEM', CBBTC: 'cbBTC', USDT: 'USDT'}
STATEVIEW = '0xa3c0c9b65bad0b08107aa264b0f3db444b867a71'  # Uniswap v4 StateView on Base
ETH_USD_FEED = '0x71041dddad3595f9ced3dccfbe3d1f4b0a16bb70'  # Chainlink ETH/USD on Base
RPCS = ['https://base-rpc.publicnode.com', 'https://base.gateway.tenderly.co', 'https://mainnet.base.org']
TICK_RANGE = 2600  # ticks walked each way from the current tick (20% is 2231 ticks down, 1823 up)

# Pools from GeckoTerminal /networks/base/tokens/VVV/pools (2026-12-17 probe) with a VVV leg and a priced quote.
# kind: cl = Uniswap v3 / Aerodrome Slipstream, v2 = Aerodrome Basic x*y=k, v4 = Uniswap v4 pool id.
POOLS = [
    ('0xdebaebe5b2729f7d62072b2ea40472d78d2c1626', 'Aero Slipstream VVV/WETH 0.276%', 'cl', WETH),
    ('0x8fc836d9650a9839e8e5c4edc22912378779ad03', 'Aero Slipstream VVV/DIEM 0.267%', 'cl', DIEM),
    ('0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce', 'Aerodrome Basic VVV/WETH', 'v2', WETH),
    ('0xc5de7f0514e7531dea5d71a30597c4cf131f533a', 'Aero Slipstream VVV/USDC 0.178%', 'cl', USDC),
    ('0x67a11022b7b6ed66f81233f6c8ed6e48f7826530', 'Uniswap v3 USDC/VVV 0.3%', 'cl', USDC),
    ('0xcfc7dc24e9d302976f0b1efb90a4d9b22b54b2a5', 'Aerodrome volatile VVV/WETH', 'v2', WETH),
    ('0xbb345d35450bf9ee76f3d2ce214e8e7ac5e1071d', 'Aerodrome Basic VVV/DIEM', 'v2', DIEM),
    ('0x1d2bdb7117a5a7d7fe4c1d95681a92e4df13bb69', 'Uniswap v3 VVV/WETH 1%', 'cl', WETH),
    ('0x9f11c9e86ef74dd8bc6b3eefa9ff20a96b7f3ffe', 'Aero Slipstream VVV/WETH 0.709%', 'cl', WETH),
    ('0x7ec6c9d993d9832aa654593f2dbc21303650bc6c', 'Aero Slipstream VVV/WETH 0.05%', 'cl', WETH),
    ('0xa135b59fe221c0c8d441294f97f96fbc37bc9fbe', 'Aero Slipstream-3 VVV/WETH 0.3%', 'cl', WETH),
    ('0xb71f09af2c373225cab7a69b26c63b3e557610cd', 'Uniswap v3 VVV/USDT 0.3%', 'cl', USDT),
    ('0x8eaf39189c73819d3949cab2b1a7afce8e3ba0d9', 'Uniswap v3 VVV/WETH 0.3%', 'cl', WETH),
    ('0x46d398a5b33709877f50c8918a7ee96f1be1d7dd', 'Aero Slipstream VVV/WETH 0.3% (old)', 'cl', WETH),
    ('0x0faae4ff5f4180b90a4234cc7877c01dbabb5d70eae518cc7b67118a96c89026', 'Uniswap v4 VVV/USDC 0.038%', 'v4', USDC),
    ('0x36d7043ec113e9926b8f98392544a1b00b027556269bd35e2945403c69806f97', 'Uniswap v4 VVV/cbBTC 0.3%', 'v4', CBBTC),
    ('0x363fe74e05aa32b2cf6fe11e632cae4eabc9238c09d3ca626ef3afd414e2944e', 'Uniswap v4 VVV/USDC 0.3%', 'v4', USDC),
]
V4_SPACINGS = list(range(1, 201)) + [250, 300, 400, 500, 1000, 2000]  # v4 spacing is not readable from StateView; probed

SEL = dict(slot0='3850c7bd', liquidity='1a686502', tickSpacing='d0c93a7c', tickBitmap='5339c296', ticks='f30dba93',
           token0='0dfe1681', token1='d21220a7', getReserves='0902f1ac', decimals='313ce567', stable='22be3de1',
           getSlot0='c815641c', getLiquidity='fa6793d5', getTickBitmap='1c7ccb4c', getTickLiquidity='caedab54',
           latestRoundData='feaf968c')


# ---------------------------------------------------------------- ABI helpers
def enc_int(v):
    return format(v & ((1 << 256) - 1), '064x')


def words(h):
    h = h[2:] if h.startswith('0x') else h
    return [h[i:i + 64] for i in range(0, len(h), 64)]


def u(w):
    return int(w, 16)


def s(w):
    v = int(w, 16)
    return v - (1 << 256) if v >> 255 else v


def addr(w):
    return '0x' + w[-40:]


# ---------------------------------------------------------------- RPC
class Rpc:
    def __init__(self, urls=None):
        self.url = None
        self.n = 0
        for url in (urls or RPCS):
            try:
                self.url = url
                self.block = int(self.batch([('eth_blockNumber', [])])[0], 16) - 2
                return
            except Exception:
                self.url = None
        raise RuntimeError('no Base RPC answered eth_blockNumber')

    def batch(self, calls, size=40):
        out = []
        for i in range(0, len(calls), size):
            chunk = calls[i:i + size]
            body = [dict(jsonrpc='2.0', id=k, method=m, params=p) for k, (m, p) in enumerate(chunk)]
            for attempt in range(4):
                req = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers={'User-Agent': UA, 'Content-Type': 'application/json'})
                try:
                    with urllib.request.urlopen(req, timeout=40) as r:
                        res = json.loads(r.read())
                    res = sorted(res, key=lambda x: x['id'])
                    bad = [x['error'] for x in res if 'error' in x and 'revert' not in str(x['error'].get('message', ''))]
                    if bad:
                        raise RuntimeError(str(bad[:2]))
                    out += [x.get('result') or 'REVERT' for x in res]  # a reverted call is kept as REVERT
                    self.n += len(chunk)
                    break
                except Exception:
                    if attempt == 3:
                        raise
                    time.sleep(2 + 3 * attempt)
            time.sleep(0.35)
        return out

    def calls(self, items):
        """items: list of (to, hexdata). Pinned to self.block."""
        tag = hex(self.block)
        return self.batch([('eth_call', [{'to': to, 'data': '0x' + data}, tag]) for to, data in items])


def _bit_ticks(word_idx, bitmap, spacing):
    return [(word_idx * 256 + b) * spacing for b in range(256) if (bitmap >> b) & 1]


def read_pools(pools, block=None, urls=None):
    rpc = Rpc(urls)
    if block is not None:
        rpc.block = block  # pinned historical block (needs an archive node, e.g. Tenderly)
    res = dict(rpc=rpc.url, block=rpc.block, pools={})
    hdr = rpc.batch([('eth_getBlockByNumber', [hex(rpc.block), False])])[0]
    res['block_time'] = int(hdr['timestamp'], 16)
    # stage 1: static and state words
    items, keys = [], []
    tokens = {VVV, WETH, USDC, DIEM, CBBTC, USDT}
    for a, name, kind, q in pools:
        if kind in ('cl', 'v2'):
            for f in ('token0', 'token1'):
                items.append((a, SEL[f])); keys.append((a, f))
        if kind == 'cl':
            for f in ('slot0', 'liquidity', 'tickSpacing'):
                items.append((a, SEL[f])); keys.append((a, f))
        if kind == 'v2':
            for f in ('getReserves', 'stable'):
                items.append((a, SEL[f])); keys.append((a, f))
        if kind == 'v4':
            for f in ('getSlot0', 'getLiquidity'):
                items.append((STATEVIEW, SEL[f] + a[2:])); keys.append((a, f))
    for t in sorted(tokens):
        items.append((t, SEL['decimals'])); keys.append((t, 'decimals'))
    items.append((ETH_USD_FEED, SEL['latestRoundData'])); keys.append(('feed', 'eth_usd'))
    r = rpc.calls(items)
    raw = {}
    for (a, f), v in zip(keys, r):
        raw.setdefault(a, {})[f] = v
    res['decimals'] = {t: u(words(raw[t]['decimals'])[0]) for t in tokens}
    w = words(raw['feed']['eth_usd'])
    res['eth_usd_chainlink'] = dict(answer=s(w[1]) / 1e8, updatedAt=u(w[3]))
    # stage 2: bitmap words (cl) and spacing probes (v4)
    items, keys = [], []
    for a, name, kind, q in pools:
        p = raw[a]
        if kind == 'cl':
            tick = s(words(p['slot0'])[1]); sp = u(words(p['tickSpacing'])[0])
            p['_tick'], p['_spacing'] = tick, sp
            for wi in range(((tick - TICK_RANGE) // sp) >> 8, (((tick + TICK_RANGE) // sp) >> 8) + 1):
                items.append((a, SEL['tickBitmap'] + enc_int(wi))); keys.append((a, ('bm', wi)))
        if kind == 'v4':
            tick = s(words(p['getSlot0'])[1]); p['_tick'] = tick
            for sp in V4_SPACINGS:
                wi = (tick // sp) >> 8
                items.append((STATEVIEW, SEL['getTickBitmap'] + a[2:] + enc_int(wi))); keys.append((a, ('probe', sp, wi)))
    r = rpc.calls(items)
    for (a, k), v in zip(keys, r):
        raw[a].setdefault('_bm', {})[json.dumps(list(k))] = v
    # stage 2b: v4 spacing check: nearest two set bits must be initialized ticks
    items, keys = [], []
    for a, name, kind, q in pools:
        if kind != 'v4':
            continue
        p = raw[a]
        for sp in V4_SPACINGS:
            wi = (p['_tick'] // sp) >> 8
            bm = u(words(p['_bm'][json.dumps(['probe', sp, wi])])[0])
            ts = sorted(_bit_ticks(wi, bm, sp), key=lambda t: abs(t - p['_tick']))[:2]
            for t in ts:
                items.append((STATEVIEW, SEL['getTickLiquidity'] + a[2:] + enc_int(t))); keys.append((a, sp, t))
    r = rpc.calls(items) if items else []
    for (a, sp, t), v in zip(keys, r):
        raw[a].setdefault('_probe_ticks', {}).setdefault(str(sp), {})[str(t)] = v
    items, keys = [], []
    for a, name, kind, q in pools:
        if kind != 'v4':
            continue
        p = raw[a]
        ok = [int(sp) for sp, d in p.get('_probe_ticks', {}).items() if d and all(u(words(v)[0]) > 0 for v in d.values())]
        p['_spacing_candidates'] = ok
        if len(ok) >= 1:
            sp = max(ok, key=lambda x: (len(p['_probe_ticks'][str(x)]), x))
            p['_spacing'] = sp
            tick = p['_tick']
            for wi in range(((tick - TICK_RANGE) // sp) >> 8, (((tick + TICK_RANGE) // sp) >> 8) + 1):
                items.append((STATEVIEW, SEL['getTickBitmap'] + a[2:] + enc_int(wi))); keys.append((a, ('bm', wi)))
    r = rpc.calls(items) if items else []
    for (a, k), v in zip(keys, r):
        raw[a].setdefault('_bm', {})[json.dumps(list(k))] = v
    # stage 3: initialized ticks inside the walked range
    items, keys = [], []
    for a, name, kind, q in pools:
        if kind not in ('cl', 'v4') or '_spacing' not in raw[a]:
            continue
        p = raw[a]; sp = p['_spacing']
        for k, v in p['_bm'].items():
            kk = json.loads(k)
            if kk[0] != 'bm':
                continue
            for t in _bit_ticks(kk[1], u(words(v)[0]), sp):
                if abs(t - p['_tick']) <= TICK_RANGE + sp:
                    if kind == 'cl':
                        items.append((a, SEL['ticks'] + enc_int(t)))
                    else:
                        items.append((STATEVIEW, SEL['getTickLiquidity'] + a[2:] + enc_int(t)))
                    keys.append((a, t))
    r = rpc.calls(items) if items else []
    for (a, t), v in zip(keys, r):
        raw[a].setdefault('_ticks', {})[str(t)] = v
    res['pools'] = raw
    res['pool_meta'] = [dict(address=a, name=n, kind=k, quote=q) for a, n, k, q in pools]
    res['n_calls'] = rpc.n
    return res


# ---------------------------------------------------------------- pool walks
def _amt(L, a, b, quote_is_1):
    lo, hi = min(a, b), max(a, b)
    return L * (hi - lo) if quote_is_1 else L * (1 / lo - 1 / hi)


def walk_cl(s0, L0, tick0, ticks, target_s, quote_is_1, covered):
    """Quote raw amount between sqrt price s0 and target_s. ticks: {tick: liquidityNet}. Returns (amount, truncated)."""
    cur, L, amt = s0, L0, 0.0
    if target_s < s0:
        for t in sorted([t for t in ticks if t <= tick0], reverse=True):
            sb = math.sqrt(1.0001 ** t)
            if sb <= target_s:
                break
            amt += _amt(L, sb, cur, quote_is_1); cur = sb; L -= ticks[t]
        amt += _amt(L, target_s, cur, quote_is_1)
        trunc = math.log(target_s ** 2) / math.log(1.0001) < covered[0]
    else:
        for t in sorted([t for t in ticks if t > tick0]):
            sb = math.sqrt(1.0001 ** t)
            if sb >= target_s:
                break
            amt += _amt(L, cur, sb, quote_is_1); cur = sb; L += ticks[t]
        amt += _amt(L, cur, target_s, quote_is_1)
        trunc = math.log(target_s ** 2) / math.log(1.0001) > covered[1]
    return amt, trunc


def pool_depth(chain, address, quote_usd_fn, vvv_ref_usd):
    """Rows: dict(side, band, quote_amt, depth_usd, vvv_price_quote, vvv_price_usd, truncated) for one pool."""
    meta = next(m for m in chain['pool_meta'] if m['address'] == address)
    p = chain['pools'][address]; dec = chain['decimals']; kind = meta['kind']; q = meta['quote']
    if kind == 'v4':
        t0, t1 = sorted([VVV, q])
    else:
        t0, t1 = addr(words(p['token0'])[0]), addr(words(p['token1'])[0])
    vvv_is_0 = (t0 == VVV)
    d0, d1 = dec[t0], dec[t1]
    qdec = d1 if vvv_is_0 else d0
    out, note = [], ''
    if kind == 'v2':
        w = words(p['getReserves']); r0, r1 = u(w[0]), u(w[1])
        if p['stable'] == 'REVERT':
            note = 'stable() reverts: x*y=k (volatile) math assumed'
        elif u(words(p['stable'])[0]):
            note = 'stable pool: x*y=k math not valid'
        rv, rq = (r0 / 10 ** d0, r1 / 10 ** d1) if vvv_is_0 else (r1 / 10 ** d1, r0 / 10 ** d0)
        px = rq / rv
        qusd = quote_usd_fn(q, px)
        for b in BANDS:
            for side, amt in (('bid', rq * (1 - math.sqrt(1 - b))), ('ask', rq * (math.sqrt(1 + b) - 1))):
                out.append(dict(side=side, band=b, quote_amt=amt, depth_usd=amt * qusd, vvv_amt=None, truncated=False))
        return dict(rows=out, vvv_price_quote=px, quote_usd=qusd, vvv_price_usd=px * qusd, note=note, vvv_is_0=vvv_is_0,
                    reserves_vvv=rv, reserves_quote=rq)
    if '_spacing' not in p:
        return dict(rows=[], note='tick spacing not identified (candidates %s)' % p.get('_spacing_candidates'), vvv_is_0=vvv_is_0)
    if kind == 'cl':
        sq = u(words(p['slot0'])[0]); L0 = u(words(p['liquidity'])[0])
        tick_net = {int(t): s(words(v)[1]) for t, v in p.get('_ticks', {}).items()}
    else:
        sq = u(words(p['getSlot0'])[0]); L0 = u(words(p['getLiquidity'])[0])
        tick_net = {int(t): s(words(v)[1]) for t, v in p.get('_ticks', {}).items()}
    s0 = sq / 2 ** 96; tick0 = p['_tick']; sp = p['_spacing']
    bms = [json.loads(k)[1] for k in p['_bm'] if json.loads(k)[0] == 'bm']
    covered = (min(bms) * 256 * sp, (max(bms) + 1) * 256 * sp - 1)
    raw_px = s0 ** 2 * 10 ** (d0 - d1)  # token1 per token0
    px = raw_px if vvv_is_0 else 1 / raw_px
    qusd = quote_usd_fn(q, px)
    for b in BANDS:
        for side, f in (('bid', 1 - b), ('ask', 1 + b)):
            target = s0 * math.sqrt(f) if vvv_is_0 else s0 / math.sqrt(f)
            amt, tr = walk_cl(s0, L0, tick0, tick_net, target, quote_is_1=vvv_is_0, covered=covered)
            amt /= 10 ** qdec
            out.append(dict(side=side, band=b, quote_amt=amt, depth_usd=amt * qusd, vvv_amt=None, truncated=tr))
    return dict(rows=out, vvv_price_quote=px, quote_usd=qusd, vvv_price_usd=px * qusd, note=note, vvv_is_0=vvv_is_0,
                n_ticks=len(tick_net), spacing=sp, active_liquidity=L0)


# ---------------------------------------------------------------- CEX books
def parse_book(name, j):
    """Return (bids, asks) as lists of (price_in_quote, size_in_VVV), best first, and the quote currency."""
    f = float
    if name == 'coinbase_spot':
        return [(f(p), f(q)) for p, q, *_ in j['bids']], [(f(p), f(q)) for p, q, *_ in j['asks']], 'USD'
    if name == 'kraken_spot':
        v = next(iter(j['result'].values()))
        return [(f(p), f(q)) for p, q, *_ in v['bids']], [(f(p), f(q)) for p, q, *_ in v['asks']], 'USD'
    if name in ('bybit_spot', 'bybit_perp'):
        return [(f(p), f(q)) for p, q in j['result']['b']], [(f(p), f(q)) for p, q in j['result']['a']], 'USDT'
    if name in ('okx_spot', 'okx_perp'):
        m = 0.1 if name == 'okx_perp' else 1.0  # VVV-USDT-SWAP ctVal 0.1 VVV
        b = j['data'][0]
        return [(f(x[0]), f(x[1]) * m) for x in b['bids']], [(f(x[0]), f(x[1]) * m) for x in b['asks']], 'USDT'
    if name == 'gate_spot':
        return [(f(p), f(q)) for p, q in j['bids']], [(f(p), f(q)) for p, q in j['asks']], 'USDT'
    if name == 'gate_perp':  # quanto_multiplier 0.1 VVV per contract
        return [(f(x['p']), f(x['s']) * 0.1) for x in j['bids']], [(f(x['p']), f(x['s']) * 0.1) for x in j['asks']], 'USDT'
    if name == 'upbit_spot':
        un = j[0]['orderbook_units']
        return [(f(x['bid_price']), f(x['bid_size'])) for x in un], [(f(x['ask_price']), f(x['ask_size'])) for x in un], 'KRW'
    if name in ('binance_perp', 'mexc_spot'):
        return [(f(p), f(q)) for p, q in j['bids']], [(f(p), f(q)) for p, q in j['asks']], 'USDT'
    if name == 'kucoin_spot':
        return [(f(p), f(q)) for p, q in j['data']['bids']], [(f(p), f(q)) for p, q in j['data']['asks']], 'USDT'
    if name == 'bithumb_spot':
        d = j['data']
        return [(f(x['price']), f(x['quantity'])) for x in d['bids']], [(f(x['price']), f(x['quantity'])) for x in d['asks']], 'KRW'
    if name.startswith('hl_perp'):
        return [(f(x['px']), f(x['sz'])) for x in j['levels'][0]], [(f(x['px']), f(x['sz'])) for x in j['levels'][1]], 'USDC'
    raise KeyError(name)


def band_sums(bids, asks, mid):
    """For each band: bid and ask (quote notional, VVV size), plus reach of each side as a fraction of mid."""
    out = {}
    for b in BANDS:
        lo, hi = mid * (1 - b), mid * (1 + b)
        out[b] = dict(bid=(sum(p * q for p, q in bids if p >= lo), sum(q for p, q in bids if p >= lo)),
                      ask=(sum(p * q for p, q in asks if p <= hi), sum(q for p, q in asks if p <= hi)))
    reach = dict(bid=(mid - min(p for p, _ in bids)) / mid if bids else 0.0,
                 ask=(max(p for p, _ in asks) - mid) / mid if asks else 0.0)
    return out, reach
