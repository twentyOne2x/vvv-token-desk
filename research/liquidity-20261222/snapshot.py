"""MS-1 depth snapshot: one pass over every VVV order book, CoinGecko tickers and Base pool state.

Read-only, public endpoints, no keys. Saves raw responses (gzip JSON) under <out>/raw/<snap_id>/.
All Base reads of one snapshot are pinned to one block number. The depth math lives in depth_lib.py
and is rerun offline by build_depth.py from these raw files.

usage: python3 -I tools/snapshot.py <MS-1 folder>
"""
import gzip, json, sys, time, urllib.request, datetime as dt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import depth_lib as L  # noqa: E402

UA = 'token desk for VVV (read-only)'
PAUSE = 0.6  # seconds between HTTP calls

# (name, venue, market, kind, set, url, level_limit, post_body)
CEX = [
    ('coinbase_spot', 'Coinbase', 'VVV-USD', 'spot', 'core', 'https://api.exchange.coinbase.com/products/VVV-USD/book?level=2', None, None),
    ('kraken_spot', 'Kraken', 'VVVUSD', 'spot', 'core', 'https://api.kraken.com/0/public/Depth?pair=VVVUSD&count=500', 500, None),
    ('bybit_spot', 'Bybit', 'VVVUSDT spot', 'spot', 'core', 'https://api.bybit.com/v5/market/orderbook?category=spot&symbol=VVVUSDT&limit=200', 200, None),
    ('okx_spot', 'OKX', 'VVV-USDT', 'spot', 'core', 'https://www.okx.com/api/v5/market/books?instId=VVV-USDT&sz=400', 400, None),
    ('gate_spot', 'Gate', 'VVV_USDT', 'spot', 'core', 'https://api.gateio.ws/api/v4/spot/order_book?currency_pair=VVV_USDT&limit=100', 100, None),
    ('upbit_spot', 'Upbit', 'KRW-VVV', 'spot', 'core', 'https://api.upbit.com/v1/orderbook?markets=KRW-VVV', None, None),
    ('binance_perp', 'Binance', 'VVVUSDT perp', 'perp', 'core', 'https://fapi.binance.com/fapi/v1/depth?symbol=VVVUSDT&limit=1000', 1000, None),
    ('bybit_perp', 'Bybit', 'VVVUSDT perp', 'perp', 'core', 'https://api.bybit.com/v5/market/orderbook?category=linear&symbol=VVVUSDT&limit=500', 500, None),
    ('okx_perp', 'OKX', 'VVV-USDT-SWAP', 'perp', 'core', 'https://www.okx.com/api/v5/market/books?instId=VVV-USDT-SWAP&sz=400', 400, None),
    ('gate_perp', 'Gate', 'VVV_USDT perp', 'perp', 'core', 'https://api.gateio.ws/api/v4/futures/usdt/order_book?contract=VVV_USDT&limit=100', 100, None),
    ('hl_perp_full', 'Hyperliquid', 'VVV perp', 'perp', 'core', 'https://api.hyperliquid.xyz/info', 20, {'type': 'l2Book', 'coin': 'VVV'}),
    ('hl_perp_sf4', 'Hyperliquid', 'VVV perp', 'perp', 'core', 'https://api.hyperliquid.xyz/info', 20, {'type': 'l2Book', 'coin': 'VVV', 'nSigFigs': 4}),
    ('hl_perp_sf3', 'Hyperliquid', 'VVV perp', 'perp', 'core', 'https://api.hyperliquid.xyz/info', 20, {'type': 'l2Book', 'coin': 'VVV', 'nSigFigs': 3}),
    ('hl_perp_sf2', 'Hyperliquid', 'VVV perp', 'perp', 'core', 'https://api.hyperliquid.xyz/info', 20, {'type': 'l2Book', 'coin': 'VVV', 'nSigFigs': 2}),
    ('mexc_spot', 'MEXC', 'VVVUSDT', 'spot', 'extended', 'https://api.mexc.com/api/v3/depth?symbol=VVVUSDT&limit=5000', 5000, None),
    ('kucoin_spot', 'KuCoin', 'VVV-USDT', 'spot', 'extended', 'https://api.kucoin.com/api/v1/market/orderbook/level2_100?symbol=VVV-USDT', 100, None),
    ('bithumb_spot', 'Bithumb', 'VVV_KRW', 'spot', 'extended', 'https://api.bithumb.com/public/orderbook/VVV_KRW?count=30', 30, None),
]
FX = [
    ('fx_kraken_usdt', 'https://api.kraken.com/0/public/Ticker?pair=USDTUSD'),
    ('fx_upbit_krw_usdt', 'https://api.upbit.com/v1/ticker?markets=KRW-USDT'),
    ('fx_coinbase_eth', 'https://api.exchange.coinbase.com/products/ETH-USD/ticker'),
    ('fx_coinbase_btc', 'https://api.exchange.coinbase.com/products/BTC-USD/ticker'),
]
CG = 'https://api.coingecko.com/api/v3/coins/venice-token/tickers?depth=true&order=volume_desc'


def now_iso():
    return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')[:-4] + 'Z'


def http(url, body=None, timeout=30):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={'User-Agent': UA, 'Accept': 'application/json', **({'Content-Type': 'application/json'} if data else {})})
    t0 = now_iso()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), t0
    except urllib.error.HTTPError as e:
        return e.code, e.read(), t0
    except Exception as e:  # network error: keep it as a refusal record
        return -1, str(e).encode(), t0


def save(d, name, obj):
    with gzip.open(d / (name + '.json.gz'), 'wt') as f:
        json.dump(obj, f)


def main():
    root = Path(sys.argv[1])
    snap_id = dt.datetime.now(dt.timezone.utc).strftime('S%Y%m%dT%H%M%SZ')
    d = root / 'raw' / snap_id
    d.mkdir(parents=True)
    log = []
    # 1. CEX books and FX, back to back
    for name, venue, market, kind, vset, url, lim, body in CEX:
        code, raw, t0 = http(url, body)
        rec = dict(name=name, venue=venue, market=market, kind=kind, set=vset, url=url, body=body, level_limit=lim, http=code, t_request=t0, t_done=now_iso())
        try:
            rec['json'] = json.loads(raw)
        except Exception:
            rec['text'] = raw[:500].decode(errors='replace')
        save(d, name, rec)
        log.append(f"{rec['t_request']} {name} http={code} bytes={len(raw)}")
        time.sleep(PAUSE)
    for name, url in FX:
        code, raw, t0 = http(url)
        rec = dict(name=name, url=url, http=code, t_request=t0)
        try:
            rec['json'] = json.loads(raw)
        except Exception:
            rec['text'] = raw[:500].decode(errors='replace')
        save(d, name, rec)
        log.append(f"{t0} {name} http={code}")
        time.sleep(PAUSE)
    # 2. Base pools, pinned to one block
    t0 = now_iso()
    try:
        chain = L.read_pools(L.POOLS)
        chain['t_request'] = t0
        chain['t_done'] = now_iso()
        save(d, 'base_pools', chain)
        log.append(f"{t0} base_pools block={chain['block']} rpc={chain['rpc']} calls={chain['n_calls']}")
    except Exception as e:
        save(d, 'base_pools', dict(error=str(e), t_request=t0))
        log.append(f"{t0} base_pools ERROR {e}")
    # 3. CoinGecko tickers with depth (public tier, about 5 calls a minute; back off on 429)
    for attempt in range(6):
        code, raw, t0 = http(CG)
        log.append(f"{t0} coingecko_tickers http={code} attempt={attempt + 1}")
        if code == 200:
            save(d, 'coingecko_tickers', dict(url=CG, http=code, t_request=t0, json=json.loads(raw)))
            break
        time.sleep(25)
    (d / 'calls.log').write_text('\n'.join(log) + '\n')
    print(snap_id)
    print('\n'.join(log))


if __name__ == '__main__':
    main()
