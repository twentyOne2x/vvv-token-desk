"""Month-start staked (sVVV) and liquid (VVV) balances for the largest stakers and a few named wallets. Read-only, resumable.
usage: python3 -I holders_hist.py <svvv holders tsv> <states dir> <out json>"""
import sys, json, glob, datetime as dt, time, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from rpc import rpc
V = '0xacfe6019ed1a7dc6f7b508c02d1b04ec88cc21bf'; S = '0x321b7ff75154472b18edb199033ff4d116f340ff'
rk = [r for r in (l.rstrip('\n').split('\t') for l in open(sys.argv[1])) if r[0].isdigit()]
addrs = [r[-2].lower() for r in rk[:25]] + ['0xc99882e7efb11e4258dfee59954226e53fef4e68']
St = sorted((json.load(open(f)) for f in glob.glob(sys.argv[2] + '/*')), key=lambda r: r['timestamp'])
def blk(d):
    t = int(dt.datetime.fromisoformat(d + 'T00:00:00+00:00').timestamp())
    if d >= '2026-11-02':                      # Base block time changed in early Nov 2026: use real blocks from daily states
        return min(St, key=lambda r: abs(r['timestamp'] - t))['block']
    return 50000000 + (t - 1786789347) // 2
dates = ['2026-%02d-01' % m for m in range(1, 13)] + ['2026-12-15']
out = sys.argv[3]; res = json.load(open(out))['bal'] if os.path.exists(out) else {}
for d in dates:
    if d in res: continue
    vals = []
    for i in range(0, len(addrs), 4):
        calls = [('eth_call', [{'to': tok, 'data': '0x70a08231' + a[2:].zfill(64)}, hex(blk(d))]) for a in addrs[i:i + 4] for tok in (S, V)]
        r = [int(x, 16) / 1e18 for x in rpc(calls, 'mainnet.base.org', tries=8)]
        vals += [[r[j], r[j + 1]] for j in range(0, len(r), 2)]; time.sleep(0.7)
    res[d] = vals
    json.dump(dict(addr=addrs, bal=res, fields=['sVVV', 'VVV']), open(out, 'w')); print(d, 'ok', flush=True)
