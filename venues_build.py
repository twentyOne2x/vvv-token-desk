"""Normalise raw venue candles into daily USD volume and close per venue.
usage: python3 -I venues_build.py <raw venues dir> <out json>"""
import sys, json, glob, datetime as dt, collections
raw, outp = sys.argv[1:3]
UTC = dt.timezone.utc
day = lambda ts: dt.datetime.fromtimestamp(ts, UTC).strftime('%Y-%m-%d')
L = lambda n: json.load(open(f'{raw}/{n}.json'))
V = collections.defaultdict(dict); C = collections.defaultdict(dict)   # venue -> day -> usd volume / close usd
def put(v, d, vol_usd, close_usd): V[v][d] = V[v].get(d, 0) + vol_usd; C[v][d] = close_usd
for f in sorted(glob.glob(f'{raw}/coinbase-*.json')):
    for t, lo, hi, o, c, vol in json.load(open(f)): put('Coinbase', day(t), vol * (o + c + hi + lo) / 4, c)
fx = {}
for f in sorted(glob.glob(f'{raw}/upbit-usdt-*.json')):
    for r in json.load(open(f)): fx[r['candle_date_time_utc'][:10]] = r['trade_price']
fxl = sorted(fx.items())
def krw(d):
    if d in fx: return fx[d]
    prev = [v for k, v in fxl if k <= d]; return prev[-1] if prev else fxl[0][1]
for f in sorted(glob.glob(f'{raw}/upbit-[0-9].json')):
    for r in json.load(open(f)):
        d = r['candle_date_time_utc'][:10]; put('Upbit', d, r['candle_acc_trade_price'] / krw(d), r['trade_price'] / krw(d))
for r in L('bithumb')['data']:
    d = day(r[0] / 1000 + 9 * 3600 - 1) if False else day(r[0] / 1000); o, c, hi, lo, vol = map(float, r[1:6]); put('Bithumb', d, vol * (o + c + hi + lo) / 4 / krw(d), c / krw(d))
k = L('kraken')['result']; k = k[[x for x in k if x != 'last'][0]]
for t, o, hi, lo, c, vwap, vol, n in k: put('Kraken', day(t), float(vol) * (float(vwap) or float(c)), float(c))
for name, f in (('Bybit spot', 'bybit-spot'), ('Bybit perp', 'bybit-perp')):
    for t, o, hi, lo, c, vol, turn in L(f)['result']['list']: put(name, day(int(t) / 1000), float(turn), float(c))
for r in L('binance-perp'): put('Binance perp', day(r[0] / 1000), float(r[7]), float(r[4]))
for r in L('gate'): put('Gate', day(int(r[0])), float(r[1]), float(r[2]))
for f in sorted(glob.glob(f'{raw}/okx-[0-9].json')):
    for r in json.load(open(f)).get('data', []): put('OKX spot', day(int(r[0]) / 1000), float(r[7]), float(r[4]))
for r in L('okx-perp').get('data', []): put('OKX perp', day(int(r[0]) / 1000), float(r[7]), float(r[4]))
for r in L('hyperliquid'): put('Hyperliquid perp', day(r['t'] / 1000), float(r['v']) * (float(r['o']) + float(r['c'])) / 2, float(r['c']))
for f in sorted(glob.glob(f'{raw}/dex-*.json')):
    for t, o, hi, lo, c, vol in json.load(open(f))['data']['attributes']['ohlcv_list']: put('Base DEX (top 5 pools)', day(t), vol, c)
json.dump(dict(volume=V, close=C, krw_per_usdt=fx), open(outp, 'w'))
for v in V: ds = sorted(V[v]); print(f"{v:<24} {ds[0]} .. {ds[-1]}  days {len(ds):>4}  total ${sum(V[v].values())/1e9:6.2f}bn")
