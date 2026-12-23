"""Daily candle history per venue for VVV, from public exchange APIs (no keys). Read-only.
usage: python3 -I venues_fetch.py <raw dir>   -> writes raw/<venue>*.json"""
import sys, json, subprocess, time, datetime as dt
from pathlib import Path
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
def get(name, url, data=None):
    p = out / (name + '.json')
    cmd = ['curl', '-sS', '-m', '30', '--compressed', '-A', UA, '-H', 'Accept: application/json', url]
    if data: cmd += ['-H', 'Content-Type: application/json', '--data', data]
    try:
        b = subprocess.check_output(cmd); json.loads(b); p.write_bytes(b); print(name, len(b)); return json.loads(b)
    except Exception as e:
        print(name, 'FAILED', str(e)[:120]); return None
now = int(time.time()); day = 86400
# Coinbase: 300 candles per call
for i in range(3):
    e = now - i * 300 * day; s = e - 300 * day
    iso = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    get(f'coinbase-{i}', f'https://api.exchange.coinbase.com/products/VVV-USD/candles?granularity=86400&start={iso(s)}&end={iso(e)}'); time.sleep(0.4)
# Upbit: 200 per call, page with `to`
to = ''
for i in range(3):
    r = get(f'upbit-{i}', 'https://api.upbit.com/v1/candles/days?market=KRW-VVV&count=200' + (f'&to={to}' if to else ''))
    if not r or len(r) < 200: break
    to = r[-1]['candle_date_time_utc'].replace('T', '%20'); time.sleep(0.4)
to = ''
for i in range(3):
    r = get(f'upbit-usdt-{i}', 'https://api.upbit.com/v1/candles/days?market=KRW-USDT&count=200' + (f'&to={to}' if to else ''))
    if not r or len(r) < 200: break
    to = r[-1]['candle_date_time_utc'].replace('T', '%20'); time.sleep(0.4)
get('bithumb', 'https://api.bithumb.com/public/candlestick/VVV_KRW/24h')
get('kraken', 'https://api.kraken.com/0/public/OHLC?pair=VVVUSD&interval=1440')
get('bybit-spot', 'https://api.bybit.com/v5/market/kline?category=spot&symbol=VVVUSDT&interval=D&limit=1000')
get('bybit-perp', 'https://api.bybit.com/v5/market/kline?category=linear&symbol=VVVUSDT&interval=D&limit=1000')
get('binance-perp', 'https://fapi.binance.com/fapi/v1/klines?symbol=VVVUSDT&interval=1d&limit=1000')
get('gate', 'https://api.gateio.ws/api/v4/spot/candlesticks?currency_pair=VVV_USDT&interval=1d&limit=900')
after = ''
for i in range(5):
    r = get(f'okx-{i}', 'https://www.okx.com/api/v5/market/history-candles?instId=VVV-USDT&bar=1Dutc&limit=100' + (f'&after={after}' if after else ''))
    if not r or not r.get('data'): break
    after = r['data'][-1][0]; time.sleep(0.3)
get('okx-perp', 'https://www.okx.com/api/v5/market/history-candles?instId=VVV-USDT-SWAP&bar=1Dutc&limit=100')
get('hyperliquid', 'https://api.hyperliquid.xyz/info', json.dumps(dict(type='candleSnapshot', req=dict(coin='VVV', interval='1d', startTime=(now - 400 * day) * 1000, endTime=now * 1000))))
for name, pool in (('dex-aero-weth', '0xdebaebe5b2729f7d62072b2ea40472d78d2c1626'), ('dex-aero-usdc', '0xc5de7f0514e7531dea5d71a30597c4cf131f533a'), ('dex-uni-usdc', '0x67a11022b7b6ed66f81233f6c8ed6e48f7826530'), ('dex-uni-weth', '0x1d2bdb7117a5a7d7fe4c1d95681a92e4df13bb69'), ('dex-aerodrome-weth', '0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce')):
    get(name, f'https://api.geckoterminal.com/api/v2/networks/base/pools/{pool}/ohlcv/day?limit=1000&currency=usd'); time.sleep(2.2)
