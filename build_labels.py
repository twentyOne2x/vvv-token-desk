"""Build the address label book used to classify VVV transfers. Sources are public and dated; every label carries its source.
usage: python3 -I build_labels.py <basescan VVV holders tsv> <dexscreener json> <geckoterminal json>... > labels.json"""
import sys, json, re
L = {}
def add(a, name, cat, src):
    a = a.lower()
    if re.fullmatch(r'0x[0-9a-f]{40}', a) and a not in L: L[a] = dict(name=name, cat=cat, src=src)
# fixed, verified from contracts / handoff
add('0x0000000000000000000000000000000000000000', 'Burn (zero address)', 'burn', 'protocol')
add('0x321b7ff75154472b18edb199033ff4d116f340ff', 'Venice staking contract', 'staking', 'handoff')
add('0xf4d97f2da56e8c3098f3a8d538db630a2606a024', 'DIEM contract', 'diem', 'handoff')
add('0x2d8cb8dc596dad0e1e34e2042e7ae6df93b11524', 'Venice treasury Safe', 'venice', 'handoff: contract owner')
add('0x4665883f3adb708f301ba75764d39ad0cd2a4d84', 'Venice-linked wallet (inferred)', 'venice', 'inference: 8.7m VVV, with the Safe matches the stated >30m')
add('0xbbbbbbbbbb9cc5e90e3b3af64bdaf62c37eeffcb', 'Morpho', 'lending', 'basescan label')
add('0x4cb16d4153123a74bc724d161050959754f378d8', 'Sablier vesting', 'vesting', 'basescan label')
add('0x9008d19f58aabd9ed0d60971565aa8510560ab41', 'CoW Protocol settlement', 'dex', 'known contract')
add('0x498581ff718922c3f8e6a244956af099b2652b2b', 'Uniswap v4 pool manager', 'dex', 'known contract')
add('0xf8191d98ae98d2f7abdfb63a9b0b812b93c873aa', 'Wintermute 4', 'mm', 'basescan label')
add('0x2cff890f0378a11913b6129b2e97417a2c302680', 'NEAR Intents treasury', 'bridge', 'basescan label')
EX = ('Bybit', 'Kraken', 'Gate', 'OKX', 'Crypto.com', 'Upbit', 'KuCoin', 'eToro', 'Robinhood', 'MEXC', 'Coinbase', 'Binance', 'Bithumb', 'HTX', 'Bitget')
for l in open(sys.argv[1]):
    r = l.rstrip('\n').split('\t')
    if r[0].isdigit() and any(k in r[1] for k in EX): add(r[7], r[1], 'cex', 'basescan label, 2026-12-16')
d = json.load(open(sys.argv[2]))
for p in d.get('pairs') or []:
    add(p['pairAddress'], f"{p['dexId']} {p['baseToken']['symbol']}/{p['quoteToken']['symbol']} pool", 'dex', 'dexscreener, 2026-12-16')
for f in sys.argv[3:]:
    for p in json.load(open(f)).get('data', []):
        a = p['attributes']; add(a['address'], f"{p['relationships']['dex']['data']['id']} {a['name']} pool", 'dex', 'geckoterminal, 2026-12-16')
json.dump(L, sys.stdout, indent=0)
