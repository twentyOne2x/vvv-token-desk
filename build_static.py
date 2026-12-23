"""VVV token desk: build the slow-moving data file (history, tables, role coverage). Read-only.
usage: python3 -I build_static.py <workspace root>   -> writes work/desk/site/data/static.json
Re-run any time; month-start chain reads are cached in work/desk/state/monthly.json.
"""
import sys, json, glob, os, re, time, datetime as dt, collections
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve(); W = ROOT / 'work'; DESK = W / 'desk'
sys.path.insert(0, str(W))
from rpc import rpc
UTC = dt.timezone.utc
V = '0xacfe6019ed1a7dc6f7b508c02d1b04ec88cc21bf'; S = '0x321b7ff75154472b18edb199033ff4d116f340ff'; Z = '0x' + '0' * 40
ts_of = lambda d: int(dt.datetime.fromisoformat(d + 'T00:00:00+00:00').timestamp())
St = sorted((json.load(open(f)) for f in glob.glob(str(ROOT / 'handoff/Evidence/Desk/states/*'))), key=lambda r: r['timestamp'])

def blk(d):
    """Base moved from 2 s to 0.2 s blocks in early Nov 2026; after that use real blocks from the retained daily states."""
    t = ts_of(d)
    if d >= '2026-11-02': return min(St, key=lambda r: abs(r['timestamp'] - t))['block']
    return 50000000 + (t - 1786789347) // 2

# ---- month-start chain state (cached) ----
cache = DESK / 'state' / 'monthly.json'
M = json.load(open(cache)) if cache.exists() else {}
dates = ['2026-%02d-01' % m for m in range(1, 13)] + ['2026-12-15']
for d in dates:
    if d in M: continue
    c = lambda to, data: ('eth_call', [{'to': to, 'data': data}, hex(blk(d))])
    r = [int(x, 16) for x in rpc([c(V, '0x18160ddd'), c(V, '0x70a08231' + Z[2:].zfill(64)), c(S, '0x18160ddd'), c(S, '0xa80152d6')], 'mainnet.base.org', tries=8)]
    M[d] = dict(supply=r[0] / 1e18, burned=r[1] / 1e18, staked=r[2] / 1e18, rate=r[3] * 31536000 / 1e18)
    json.dump(M, open(cache, 'w')); time.sleep(0.5)

# ---- prices ----
cg = json.load(open(W / 'prices-2026-12-15/cg-venice-token.json'))
day = lambda t: dt.datetime.fromtimestamp(t / 1000, UTC).date()
P = {str(day(t) - dt.timedelta(days=1)): p for t, p in cg['prices']}          # 00:00 print is the prior day's close
ven = json.load(open(DESK / 'venues-daily.json')); VOL = ven['volume']; CLOSE = ven['close']
for d, p in CLOSE['Coinbase'].items(): P.setdefault(d, p)
def px(d):
    for k in range(6):
        x = str(dt.date.fromisoformat(d) - dt.timedelta(days=k))
        if x in P: return P[x]

monthly = []
for a, b in zip(dates, dates[1:]):
    x, y = M[a], M[b]; issued = y['supply'] - x['supply']; burned = y['burned'] - x['burned']
    days = [str(dt.date.fromisoformat(a) + dt.timedelta(n)) for n in range((dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days)]
    ap = sum(px(q) for q in days) / len(days)
    monthly.append(dict(month=a[:7], issued=round(issued), burned=round(burned), burned_usd=round(burned * ap), avg_price=round(ap, 2),
                        staked_end=round(y['staked']), rate_end=round(y['rate']), partial=b.endswith('-15')))
points = [dict(date=d, staked=round(M[d]['staked']), rate=round(M[d]['rate']), supply=round(M[d]['supply'] - M[d]['burned']), price=round(px(d), 3)) for d in dates]

# ---- venue volume by week and type ----
TYPE = {'Coinbase': 'spot', 'Upbit': 'spot', 'Bithumb': 'spot', 'Kraken': 'spot', 'Bybit spot': 'spot', 'Gate': 'spot', 'OKX spot': 'spot',
        'Bybit perp': 'perp', 'Binance perp': 'perp', 'OKX perp': 'perp', 'Hyperliquid perp': 'perp', 'Base DEX (top 5 pools)': 'dex'}
weeks = collections.OrderedDict()
d0 = dt.date(2025, 12, 29)
while d0 <= dt.date(2026, 12, 7):
    days = [str(d0 + dt.timedelta(n)) for n in range(7)]
    w = dict(week=str(d0), perp=0, spot=0, dex=0, close=CLOSE['Coinbase'].get(days[-1]) or px(days[-1]))
    for v, t in TYPE.items(): w[t] += sum(VOL[v].get(q, 0) for q in days)
    if days[-1] < min(VOL['Base DEX (top 5 pools)']): w['dex'] = None  # no Base DEX series before 2026-06-17: unknown, not 0
    weeks[str(d0)] = {k: (round(x) if isinstance(x, float) and k != 'close' else x) for k, x in w.items()}; d0 += dt.timedelta(7)
def window(label, a, b, note):
    A, B = dt.date.fromisoformat(a), dt.date.fromisoformat(b); days = [str(A + dt.timedelta(n)) for n in range((B - A).days + 1)]
    tot = {v: sum(VOL[v].get(q, 0) for q in days) for v in VOL}; s = sum(tot.values())
    kp = [(CLOSE['Upbit'][q] / CLOSE['Coinbase'][q] - 1) * 100 for q in days if q in CLOSE['Upbit'] and q in CLOSE['Coinbase']]
    return dict(label=label, start=a, end=b, p0=CLOSE['Coinbase'].get(days[0]), p1=CLOSE['Coinbase'].get(days[-1]), total=round(s),
                perp=round(100 * sum(t for v, t in tot.items() if TYPE[v] == 'perp') / s), spot=round(100 * sum(t for v, t in tot.items() if TYPE[v] == 'spot') / s),
                top=[[v, round(100 * t / s)] for v, t in sorted(tot.items(), key=lambda x: -x[1])[:4]], korea_premium=round(max(kp), 1) if kp else None, note=note)
rallies = [window('Week to 1 Mar', '2026-02-23', '2026-03-01', 'Emission cut and airdrop-burn news; no new listing'),
           window('Week to 10 May', '2026-05-04', '2026-05-10', 'Run-up before the Upbit listing (12 May)'),
           window('Upbit listing', '2026-05-11', '2026-05-20', 'Upbit took 5% of volume and showed no Korea premium'),
           window('Week to 23 Aug', '2026-08-17', '2026-08-23', 'Revenue passes $100m annualized'),
           window('Volume spike', '2026-09-07', '2026-09-13', 'OKX futures open; largest volume days of the year'),
           window('Run to the high', '2026-09-14', '2026-09-22', 'All-time high $34.53 on 21 Sep'),
           window('Last 7 days', '2026-12-09', '2026-12-15', 'Emission cut to 1.0m announced 9 Dec')]
ytd = {v: sum(x for q, x in VOL[v].items() if '2026-01-01' <= q <= '2026-12-15') for v in VOL}; s = sum(ytd.values())
venue_ytd = [dict(name=v, type=TYPE[v], usd=round(t), share=round(100 * t / s, 1)) for v, t in sorted(ytd.items(), key=lambda x: -x[1])]

# ---- labelled wallets by month ----
eb = json.load(open(W / 'market-2026-12-16/exchange-balances.json')); n = eb['n_ex']; ks = sorted(eb['bal'])
ix = {nm: i for i, nm in enumerate(eb['names'])}
wallets = [dict(date=k, exchanges=round(sum(eb['bal'][k][:n])), vesting=round(eb['bal'][k][ix['SablierV2 : LockupLinear']]), safe=round(eb['bal'][k][ix['rank3 0x2D8CB8']]),
                venice2=round(eb['bal'][k][ix['rank4 0x466588']]), morpho=round(eb['bal'][k][ix['Morpho: Morpho']]), wintermute=round(eb['bal'][k][ix['Wintermute 4']])) for k in ks]
exch_now = sorted([dict(name=eb['names'][i], vvv=round(eb['bal'][ks[-1]][i])) for i in range(n)], key=lambda x: -x['vvv'])

# ---- largest stakers ----
hh = json.load(open(DESK / 'holders-hist.json')); hk = sorted(hh['bal'])
NOTE = {'0x2d8cb8dc596dad0e1e34e2042e7ae6df93b11524': 'Venice treasury Safe', '0x0792b96ab761071a9ff00913a41f2a5932b9f3bb': None}
stakers = []
for i, a in enumerate(hh['addr']):
    ser = [round(hh['bal'][k][i][0] + hh['bal'][k][i][1]) for k in hk]
    grow = [y - x for x, y in zip(ser, ser[1:])]
    steady = sum(1 for g in grow[:9] if 60000 <= g <= 160000) >= 7
    tag = 'Venice treasury Safe' if a.startswith('0x2d8cb8dc') else ('Morpho borrower' if a.startswith('0xc99882e7') else ('Receives the vesting stream (seen 15 to 16 Dec); has been reducing since October' if a.startswith('0x0792b96a') else 'Largest vesting recipient (2.25m VVV stream). Restakes what vests, about 100k a month' if steady else ('Flat all year' if max(ser) - min(ser) < 0.05 * max(ser) and min(ser) > 0 else '')))
    stakers.append(dict(rank=i + 1 if i < 25 else None, addr=a, series=ser, now=ser[-1], jan=ser[0], tag=tag))

BURN_DAY = [0]


def _calendar():
    import datetime as D, glob, calendar as C
    L = json.load(open(DESK / 'site' / 'data' / 'live.json')); px = (L.get('perp_now') or {}).get('price') or L['market']['price']
    S = []
    for f in sorted(glob.glob(str(DESK / 'raw' / 'sablier' / 'streams*.json'))):
        if 'table' in f: continue
        S += json.load(open(f))['data']['LockupStream']
    seen = set(); S = [s for s in S if not ((s['contract'], s['tokenId']) in seen or seen.add((s['contract'], s['tokenId'])))]
    asof = D.datetime.now(D.timezone.utc); now = asof.timestamp()
    rows = []
    for s in S:
        d = int(s['depositAmount']) / 1e18; w = int(s['withdrawnAmount']) / 1e18; st, en = int(s['startTime']), int(s['endTime'])
        rows.append(dict(recipient=s['recipient'], sender=s['sender'], start=st, end=en, deposit=d, withdrawn=w, canceled=bool(s['canceled']), cat=s['category']))
    live = [r for r in rows if not r['canceled'] and r['end'] > now and r['cat'] == 'LockupLinear']
    def vest(r, a, b):  # VVV vesting between two timestamps, linear
        lo, hi = max(a, r['start']), min(b, r['end']); return r['deposit'] * max(0, hi - lo) / (r['end'] - r['start'])
    steps = [(D.datetime(2026, 10, 1, tzinfo=D.timezone.utc).timestamp(), 2.0e6), (D.datetime(2027, 1, 5, tzinfo=D.timezone.utc).timestamp(), 1.8e6),
             (D.datetime(2027, 2, 5, tzinfo=D.timezone.utc).timestamp(), 1.5e6), (D.datetime(2027, 3, 5, tzinfo=D.timezone.utc).timestamp(), 1.0e6)]
    def emit(a, b):
        tot = 0
        for i, (t0, rate) in enumerate(steps):
            t1 = steps[i + 1][0] if i + 1 < len(steps) else 9e12; lo, hi = max(a, t0), min(b, t1)
            if hi > lo: tot += rate * (hi - lo) / (365 * 86400)
        return tot
    nov = [m for m in monthly if m['month'] == '2026-11'][0]; burn_usd_month = nov['burned_usd']
    months = []
    for k in range(0, 8):
        y, m = 2026 + (11 + k) // 12, (11 + k) % 12 + 1
        a = D.datetime(y, m, 1, tzinfo=D.timezone.utc).timestamp(); bq = D.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=D.timezone.utc).timestamp()
        e = emit(a, bq); v = sum(vest(r, a, bq) for r in live); bu = burn_usd_month / px * (bq - a) / (30 * 86400)
        months.append(dict(month='%d-%02d' % (y, m), emitted=round(e), vesting=round(v), burned=round(bu), net=round(e + v - bu)))
    big = sorted(live, key=lambda r: -(r['deposit'] - r['withdrawn']))
    fmt = lambda ts: D.datetime.fromtimestamp(ts, D.timezone.utc).strftime('%Y-%m-%d')
    jan = [r for r in live if fmt(r['end']) == '2027-01-27']; later = [r for r in live if fmt(r['end']) != '2027-01-27']
    canceled = [r for r in rows if r['canceled']]
    streams = [[r['recipient'], fmt(r['start']), fmt(r['end']), round(r['deposit']), round(r['withdrawn']), round(r['deposit'] - r['withdrawn']), round(vest(r, now, r['end'])), round(r['deposit'] - r['withdrawn'] - vest(r, now, r['end'])), round(r['deposit'] * 86400 / (r['end'] - r['start']), 1)] for r in big[:20]]
    ev = [['2025-01-27', 'Launch', 'VVV launches on Base. Emissions start at 14m a year.'],
          ['2025-07-27', 'Vesting starts', '%d streams from the Venice Safe start, %s VVV in total, linear to 27 Jan 2027.' % (len(jan) + sum(1 for r in canceled if fmt(r['end']) == '2027-01-27'), format(round(sum(r['deposit'] for r in rows if fmt(r['end']) == '2027-01-27')), ','))],
          ['2026-02 to 2026-10', 'Emission cuts', 'On chain at month starts: 8.0m (Feb), 6.0m (Mar), 5.0m (Jun), 4.0m (Jul), 3.0m (Aug), 2.5m (Oct), 2.0m (Nov). '],
          ['2026-12-07', 'Largest single burn', 'Announced by Venice on X. December 1 to 14 burned 43,677 VVV ($1.0m).'],
          ['2027-01-05', 'Emission cut', '2.0m to 1.8m VVV a year (announced 9 Dec). Yield about %.1f%%.' % (1.8e6 / L['chain']['staked'] * 100)],
          ['2027-01-27', 'Main vesting ends', '%d streams end. %s VVV still inside them today, of which %s has vested and not been withdrawn.' % (len(jan), format(round(sum(r['deposit'] - r['withdrawn'] for r in jan)), ','), format(round(sum(vest(r, r['start'], now) - r['withdrawn'] for r in jan)), ','))],
          ['2027-02-05', 'Emission cut', '1.8m to 1.5m VVV a year. Yield about %.1f%%.' % (1.5e6 / L['chain']['staked'] * 100)],
          ['2027-03-05', 'Emission cut', '1.5m to 1.0m VVV a year. Yield about %.1f%%.' % (1.0e6 / L['chain']['staked'] * 100)],
          ['other dates', 'Smaller streams', '%d streams, %s VVV left, ending between %s and %s.' % (len(later), format(round(sum(r['deposit'] - r['withdrawn'] for r in later)), ','), min(fmt(r['end']) for r in later), max(fmt(r['end']) for r in later))],
          ['no date', 'DIEM target', 'DIEM supply is %s of a 40,000 target. Venice raised the target four times in August and September 2026.' % format(round(L['chain']['diem']), ',')],
          ['no date', 'Venice treasury', 'About 30.5m VVV in two wallets, in no stream and under no on-chain lock. The investor grant (1.5m) and warrants (5m) do not appear as streams.']]
    return dict(asof=asof.strftime('%Y-%m-%d %H:%M UTC'), price=px, events=ev, months=months, streams=streams,
                totals=dict(streams=len(rows), live=len(live), canceled=len(canceled), deposited=round(sum(r['deposit'] for r in rows)), withdrawn=round(sum(r['withdrawn'] for r in rows)),
                            left_live=round(sum(r['deposit'] - r['withdrawn'] for r in live)), jan_left=round(sum(r['deposit'] - r['withdrawn'] for r in jan)), jan_n=len(jan), later_left=round(sum(r['deposit'] - r['withdrawn'] for r in later)),
                            from_safe=sum(1 for r in rows if r['sender'].startswith('0x2d8cb8dc'))),
                burn=dict(month_usd=round(burn_usd_month), note='Burn assumption: the November 2026 amount ($%s) every month, at today\'s price. Emissions follow the announced steps. Vesting follows the stream schedule.' % format(round(burn_usd_month), ',')))

def _tickets():
    """Answers delivered by the fleet tickets (work/fleet/results, copied from the AX102 by fleet/fetch_results.sh)."""
    out = []
    for d in sorted((W / 'fleet' / 'results').glob('OWNER-VENICE-DESK-*')):
        try: j = json.loads((d / 'desk.json').read_text())
        except Exception: continue
        fl = ''
        try: fl = json.loads((d / 'RESULT.json').read_text()).get('final_line', '')
        except Exception: pass
        st = 'done' if ' READY ' in fl else ('partial' if ' PARTIAL ' in fl or str(j.get('status', '')).upper().startswith('PARTIAL') else 'draft')
        tid = d.name.replace('OWNER-VENICE-DESK-', ''); area, n = tid.rsplit('-', 1)
        out.append(dict(id=tid, area=area.title(), n=int(n), status=st, title=str(j.get('title', ''))[:300], answer=str(j.get('answer', ''))[:900], asof=str(j.get('asof', ''))[:40]))
    order = ['Supply', 'Burn', 'Market', 'Risk', 'Holders', 'Model', 'Ecosystem']
    out.sort(key=lambda x: (order.index(x['area']) if x['area'] in order else 9, x['n']))
    return dict(rows=out, booked=101)


def _checks():
    """Data checks: the Alchemy against Tenderly comparison (rerun by the desk) and checks the tickets ran and reported, each with its source."""
    out = []
    T = DESK / 'raw' / 'transfers'
    for name, f in (('Transfer history, sample: Alchemy against Tenderly, row by row', 'compare-sample.json'), ('Transfer history, full: Alchemy against Tenderly, every overlapping slice', 'compare-full.json')):
        try:
            r = json.loads((T / f).read_text())
            st = 'pass' if r['verdict'] == 'MATCH' else 'fail'
            res = '%s: %d slices, %s rows against %s rows, %d differences' % (r['verdict'], r['chunks'], format(r['rows_a'], ','), format(r['rows_b'], ','), sum(r['diffs'].values()))
        except Exception:
            st, res = 'pending', 'not run yet'
        out.append(dict(name=name, status=st, result=res, source='desk rerun, work/desk/raw/transfers/' + f))
    try:
        L = json.loads((DESK / 'labels.json').read_text()); vals = list(L.values()) if isinstance(L, dict) else L
        g = sum(1 for v in vals if v.get('grade')); out.append(dict(name='Every wallet label carries an evidence grade', status='pass' if g == len(vals) else 'fail', result='%d of %d labels graded' % (g, len(vals)), source='desk, labels.json'))
    except Exception:
        pass
    R = [('Exchange wallet balances: replayed transfers against the chain', 'pass', '16 labelled wallets at 2 blocks equal to the last digit', 'ticket MARKET-9'),
         ('Supply bookkeeping: 30 days of mint logs against the change in total supply', 'pass', '186,094 VVV minted, equal to the totalSupply change exactly', 'ticket ECOSYSTEM-8'),
         ('Emission rate: the announced yearly figure against the stored per-second value', 'pass', '2.0m a year gives 63,419,583,967,529,173 wei a second, the on-chain value', 'ticket ECOSYSTEM-19'),
         ('Venice share of emissions: formula against 7 days of mint logs', 'pass', '2,028.05 VVV measured against 2,017.53 by formula (+0.52%)', 'ticket HOLDERS-5'),
         ('Rate changes: rate read one block before and at each change', 'pass', '8 changes, each found two ways (Safe service and bisection)', 'ticket SUPPLY-1'),
         ('Price: 7 venues at the same minute', 'pass', 'spread 0.5%', 'ticket MARKET-1'),
         ('Order book depth: Coinbase book against CoinGecko cost to move 2%', 'pass', 'within 6% at two times (limit 30%)', 'ticket MARKET-7, draft'),
         ('Lead and lag statistics: rerun with the same seed', 'pass', 'identical output', 'ticket MARKET-2'),
         ('Burn ledger completeness', 'partial', 'transactions only to 2026-03-23 until the full history is in', 'ticket BURN-1')]
    out += [dict(name=n, status=s, result=r, source=src) for n, s, r, src in R]
    return out


def _outside():
    """Our numbers against Blockworks' Venice disclosure (filed 28 Jul 2026, read 16 Dec) and other public pages. Saved: work/sources-2026-12-16/."""
    BW = 'Blockworks disclosure, filed 28 Jul 2026'
    return [
        ['Airdrop burn, Mar 2025', BW + ': 33,539,739 unclaimed airdrop VVV burned 12 Mar 2025', 'Chain (BURN-1): 32,509,739 airdrop burn plus 1,030,001 buyback burn = 33,539,740', 'match', 'Same total; Blockworks counts the buyback burn inside the airdrop burn.'],
        ['Emission cuts', BW + ': 14m, 10m (20 Aug 2025), 8m (23 Oct), 6m (10 Feb 2026), 5m (1 May), 4m (1 Jun), 3m (1 Jul)', 'Chain (SUPPLY-1): the same steps, plus 2.5m (1 Sep) and 2.0m (1 Oct) after the filing; 6m executed 11 Feb', 'match', 'Announced date against executed block, a day apart once.'],
        ['Team vesting', BW + ': 10m team, 25% at launch, 7.5m streaming 24 months to Jan 2027', 'Chain (SUPPLY-2): team streams end 27 Jan 2027; 218,940 VVV more in six Safe streams to 2 Mar 2030', 'match, we see more', 'The six later streams are not in the filing.'],
        ['Control', BW + ': VVV owner is the staking proxy (UUPS), owned by a 4 of 6 Safe; mint uncapped', 'Chain (control.json, SUPPLY-5): same; no timelock, module or guard', 'match', ''],
        ['Market maker', BW + ': no market maker agreement or token loan publicly disclosed', 'Chain (MARKET-6, MARKET-12; no independent check): 2.0m VVV out to a Wintermute-labelled wallet in Jan 2025; 1.35m back from Wintermute 4 on 26 Jan 2026, through a go-between that also took 0.65m from the Safe itself and returned 2.0m to it', 'differs', 'Not a contradiction: Blockworks reports disclosures, the chain shows a loan-shaped round trip. See Notes for me.'],
        ['Audit', BW + ': Trust Security audit of the token contracts at trust-security.xyz/venice-ai-audit (via the Moonwell proposal)', 'That address returned 404 on 16 Dec; CertiK lists none', 'open', 'Find the report through the Moonwell forum post before saying there is no audit.'],
        ['Revenue', BW + ': profitable from Q1 2026, run rate above $70m', 'Founder posts: $100m (17 Aug), over $150m (14 Oct), $200m (24 Nov)', 'consistent', 'Different dates, one rising series; all founder-stated, unaudited.'],
        ['Team size', BW + ': about 45 people (Jul 2026)', 'LinkedIn 44 (16 Dec)', 'match', ''],
        ['Circulating supply', BW + ': about 47m (Jul 2026)', 'CoinGecko 49.6m now; outside the burn address 81.4m', 'consistent', 'Circulating excludes Venice Safes, the vesting contract and staking, so it is a convention, not a chain number.'],
    ]


def _private():
    """Open questions for Venice that fit no fix-list item (the others are now fix-list items scored on the worst plausible answer, each with its Question for Venice). Checked by the questions round (work/questions-tickets)."""
    return [
 {
  "t": "Vesting end on 27 Jan 2027",
  "s": "measured (SUPPLY-2, VERIFY-35); recipient selling traced by SUPPLY-3 and not rebuilt by VERIFY-35; the related treasury and investor questions are in fix list SUP-1",
  "facts": "The 12 vesting streams in Sablier 0x4cb16d41, which by their dates hold the team allocation (SUPPLY-2, inferred), end on 27 Jan 2027, with 590,375 VVV still inside them at Base block 71,175,157 (16 Dec 2026), about $15.5m at $26.25 (Base block 71,601,134, 17 Dec 2026). After that, 218,940 VVV stays in six Safe streams, the last ending 2 Mar 2030, and all 19 live vesting streams can be canceled by the Safe. SUPPLY-3 traced the 38 vesting recipients to Base block 71,171,549 (16 Dec 2026): they sold 11.2% of the 10.28m VVV they received on DEXs (13.3% counting their direct exchange deposits), 48.2% is still staked, and 34.8% was passed to other wallets, at least 0.92m VVV of which reached exchanges one hop later (inference), so their selling could be higher, toward 48% if all of it was sold. At Base block 71,175,157 the eight Safes sharing Venice's six keys held 30,985,481 VVV in no lock (VERIFY-35), and the 6.5m VVV investor package had no stream on chain (SUPPLY-2).",
  "ask": "Confirm the end of team vesting with these numbers, and say in the same statement that 218,940 VVV keeps unlocking until 2 Mar 2030 and that every vesting stream can still be canceled by the Safe. No score rests on this statement; the questions on the 31m treasury VVV and the 6.5m investor package, which carry SUP-1's score of 5, are asked in SUP-1."
 }
]


GROUPS = [('contracts', 'Contracts', 'Work with engineering on token contract architecture, vesting mechanics, streaming systems, and treasury tooling', ('D5', 'D6', 'D8')),
          ('security', 'Security', 'Partner with auditors to validate protocol safety and economic attack resistance', ('D7',)),
          ('design', 'Design', 'Model incentive mechanisms, emissions schedules, staking systems, and rewards programs', ('D1', 'D3')),
          ('operations', 'Operations', 'Build dashboards for token supply, circulation, liquidity, and governance, and run economic simulations', ('D4', 'D9', 'D10', 'D12', 'D13')),
          ('strategy', 'Strategy', 'Work with leadership, Product, Finance, and Legal on token utility and long-term sustainability', ('D2', 'D11', 'D14', 'D15', 'D16', 'D17'))]


def _heads():
    out = {}
    for f in list((W / 'tickets-2026-12-16' / 'heads').glob('VENICE-DESK-*.head.txt')) + list((W / 'tickets-2026-12-16' / 'heads-sec').glob('VENICE-DESK-*.head.txt')):
        s = f.read_text(); tid = re.search(r'(?m)^ID: VENICE-DESK-(\S+)', s).group(1)
        out[tid] = dict(title=re.search(r'(?m)^TITLE: (.*)$', s).group(1), duties=re.findall(r'D\d+', re.search(r'(?m)^DUTY:([^|]*)', s).group(1)))
    return out


def _verify():
    """Check status per answer: hand checks in desk/verify.json, then VERIFY ticket results (desk.json "verify" key) on top."""
    v = {k: x for k, x in json.load(open(DESK / 'verify.json')).items() if not k.startswith('_')}
    for f in sorted(glob.glob(str(W / 'fleet/results/OWNER-VENICE-DESK-VERIFY-*/desk.json'))):
        try:
            for k, x in (json.load(open(f)).get('verify') or {}).items():
                k = k.replace('OWNER-VENICE-DESK-', '').replace('VENICE-DESK-', '')
                if isinstance(x, dict) and x.get('v') in ('confirmed', 'partly', 'disputed', 'unproved'): v[k] = x
        except Exception as e:
            print('verify read failed', f, e, file=sys.stderr)
    return v


def _work():
    """Coverage per posting heading and the status of every ticket (queue states copied from the AX102 by fleet/fetch_results.sh)."""
    H = _heads()
    try: Q = json.loads((W / 'fleet' / 'results' / 'queue.json').read_text())
    except Exception: Q = {}
    ans = {}
    for d in (W / 'fleet' / 'results').glob('OWNER-VENICE-DESK-*'):
        try: ans[d.name.replace('OWNER-VENICE-DESK-', '')] = str(json.loads((d / 'desk.json').read_text()).get('answer', ''))[:700]
        except Exception: pass
    def st(i):
        s = (Q.get(i) or {}).get('state', '?')
        return 'done' if s == 'DONE' else 'running' if s in ('LAUNCHED', 'LAUNCHING') else 'waiting' if s in ('READY', 'BACKLOG', 'REFUSED') else s.lower()
    cov = []
    for g, name, line, ds in GROUPS:
        ids = [i for i, h in H.items() if set(h['duties']) & set(ds)]
        cov.append(dict(id=g, name=name, line=line, booked=len(ids), done=sum(st(i) == 'done' for i in ids), running=sum(st(i) == 'running' for i in ids)))
    rows = {i: dict(id=i, title=h['title'][:220], status=st(i), answer=ans.get(i, '')) for i, h in H.items()}
    return dict(coverage=cov, rows=rows)


def _contracts():
    """Contract map from RISK-5, RISK-6 and RISK-7 (Base, read 16 Dec 2026)."""
    return [
        ['VVV token', '0xacfe...21bf', 'ERC-20 (Solmate); one privileged function, mint', 'Staking proxy (owner)', 'No', 'Trust Security, 21 Jan 2025 (public report)'],
        ['Staking (proxy and StakingV2)', '0x321b...40ff, impl 0xe37a...48ca', 'Stake, rewards, emission rate, treasury share, stake locked for DIEM; the only minter of VVV', 'Owner Safe, 4 of 6, no timelock', 'Yes, UUPS; upgraded once, 20 Aug 2025 (then 2 signatures)', 'Trust Security, 21 Jan and 30 Apr 2025 (public reports)'],
        ['DIEM', '0xf4d9...a024', 'API credit token; minted and burned only by staking against locked stake', 'Owner Safe holds the admin role', 'No', 'Trust Security, 30 Apr 2025 (public report)'],
        ['Utilization Oracle', '0x9c4d...', 'Input of the 2025 treasury share rule; one relayer key, last update 30 Jun 2026', 'Owner Safe', 'No', 'Trust Security, 21 Jan 2025 (public report)'],
        ['Owner Safe', '0x2d8c...1524', 'Controls everything above; 168 transactions', 'Six signers; threshold 2 until Sep 2025, 3 until Apr 2026, 4 now', 'Safe 1.4.1', 'Safe is audited'],
        ['EmergencyTimelockController', '0xa4cd...', '600 s delay; both Safes propose, anyone executes; an emergency Safe can run any call at once; staking, VVV and DIEM are not behind it', 'Owner Safe and an emergency Safe that needs one signature', 'No', 'No public report; Trust Security lists its review as in progress since 3 Jul 2026'],
        ['Sablier Lockup (six contracts)', 'various', 'Team and later vesting streams; the Safe can cancel the 38 streams it sent', 'Sablier admin (limited)', 'No', 'Yes (Sablier)'],
        ['Morpho Blue VVV markets', 'Morpho', 'VVV posted as loan collateral; 661,901 VVV today', 'Morpho', 'No', 'Yes (Morpho)'],
    ]


def _findings():
    R = DESK / 'raw'
    bot = json.load(open(R / 'burn-bot-balance.json')); d = bot['daily']; spend = [d[i + 1] - d[i] for i in range(len(d) - 1) if d[i + 1] > d[i]]
    ups = json.load(open(R / 'burn-bot-topups.json'))
    BURN_DAY[0] = 31005  # VERIFY-13: $930,137 over 30 days of hourly USDC balanceOf and nonce reads to block 71,191,375 (16 Dec 2026); the mean of the positive daily differences above (the 18 days the balance rose) is not a spend measure
    return dict(
        burns=[['Rule, in Venice\'s words', 'Three channels (Venice blog). Every new subscription buys and burns VVV: $2 for Pro, $5 for Pro+, $10 for Max. $5 of every $100 of API credits bought does the same (since about August 2026). On top, discretionary burns "funded by a portion of revenue" since November 2025. So no: not the API only. Subscriptions, credits and discretionary.'],
               ['How', 'A bot wallet (0xe3157f...82e7) spends about $5 of USDC every 1.4 seconds: USDC to WETH to VVV on Aerodrome, with the VVV sent straight to the zero address. It has sent about 890,000 transactions.'],
               ['How much', 'The bot spent $%s a day on average over 30 days of hourly USDC balance reads to block 71,191,375 (16 Dec 2026; $930,137 in total, VERIFY-13); single days ranged from $24,000 to $57,000. 2,813 burns in 8.3 hours on 16 Dec destroyed 463 VVV.' % format(BURN_DAY[0], ',')],
               ['Funded by', 'Round top-ups of USDC: $75,000 (7 Dec), $150,000 (11 Dec), $75,000 (16 Dec), all from one contract (0xbf2f12...59b4) that holds $3.7m USDC and 373 ETH. Its twin (0x4b5c71...34f6) carries the Basescan tag "Coinbase Deposit", so the dollars most likely arrive from a Coinbase account (inferred). That fits company revenue held off chain; the split between subscriptions and credits is not visible on chain.'],
               ['What the size implies', 'The bot fires at a constant pace with a constant size, so it is a daily budget sliced thin, not one burn per customer purchase. 5% of a $200m revenue run rate is $27,400 a day; the bot averaged $31,005 a day over 30 days to block 71,191,375 (16 Dec 2026, VERIFY-13), 5.7% of that run rate. So the programmatic burn behaves like 5 to 6% of revenue (my inference). Single days ranged from $24,000 to $57,000 over those 30 days (VERIFY-13), so the spend of one day says little about the run rate.'],
               ['Also', 'Venice adds discretionary burns on top (the largest, $535,000, on 7 Dec, in its own post). November burned 54,129 VVV ($1.21m) in total, about 7% of a $200m revenue run rate.'],
               ['Against issuance', 'Burned as a share of issued: 7% in January, 33% in November, 57% in 1 to 14 December.']],
        borrower=dict(rows=[
            ['Borrowed on Morpho', '$6.7m', 'Ten round draws of USDC between 20 Nov and 15 Dec 2026 (first $2.0m)'],
            ['Sent to Coinbase', '$3.7m', 'Four transfers ($2.0m, $0.4m, $0.5m, $0.8m) to fresh addresses that forwarded everything within 8 minutes to wallets tagged Coinbase 42, Coinbase 25 and Coinbase 35 on Basescan. That is how a Coinbase deposit looks on chain.'],
            ['Came back from Coinbase', '$0.9m', '$0.5m and $0.4m on 30 Nov, one from an address tagged Coinbase Deposit'],
            ['Bought VVV on Base', '$3.9m', '168,304 VVV at about $23.17 on average, in $100,000 to $250,000 orders through CoW and one 20-part order every 6 minutes. Posted as more collateral.'],
            ['USDC left in the wallet', '$0', 'Nothing was kept']],
            note='So it is a leveraged long, and about $2.8m net went to Coinbase, where it cannot be followed: it may be cash, more VVV bought there, or futures margin.'),
        stability=dict(rows=[
            ['Price, 15 Dec close', '$23.01', '14 times the 1 Jan 2026 price of $1.64'],
            ['Daily swings, last 30 days', '131% a year', 'Bitcoin 84%, Ether 74% over the same days'],
            ['Daily swings, 2026', '151% a year', 'Bitcoin 50%, Ether 62%'],
            ['Days that moved more than 10%', '56 of 349', '150 days moved more than 5%'],
            ['Below the 2026 high', '28%', 'High close $31.96 on 21 Sep'],
            ['Largest fall in 2026', '52%', '$3.49 on 13 Jan to $1.66 on 5 Feb']],
            note='Not stable. It moves about twice as much as Bitcoin from day to day.'))

def _access():
    L = json.load(open(DESK / 'site' / 'data' / 'live.json'))
    px = (L.get('perp_now') or {}).get('price') or L['market']['price']
    c = L['chain']; y = c['rate_per_year'] / c['staked']
    d = lambda v: '$' + format(round(v), ',')
    diem = 1860.0; mint = 467.7
    return dict(sub='VVV at $%.2f, yield %.1f%%. DIEM price about $1,860 on Base pools (15 Dec). Mint rate from 190 mint events, 8 to 15 Dec.' % (px, y * 100), rows=[
        ['Pro plan, paid in dollars', '$18 a month', '$216', 'Nothing tied up'],
        ['Pro plan, by staking 100 VVV', d(100 * px) + ' tied up', 'No fee; the stake also earns about ' + d(100 * px * y) + ' a year in VVV', 'Cheaper than paying only if VVV holds its value: a 9% fall costs a year of Pro'],
        ['API credit of $1 a day, paid in dollars', '$1 a day', '$365', 'Nothing tied up'],
        ['API credit of $1 a day, by buying one DIEM', d(diem) + ' once', 'Pays back in about %.1f years of full use' % (diem / 365), 'Can be resold; credit unused in a day is lost'],
        ['API credit of $1 a day, by minting one DIEM', 'Lock about %d VVV (%s)' % (round(mint), d(mint * px)), 'No fee; locked stake earns 80% of yield, about ' + d(mint * px * y * 0.8) + ' a year', 'Six times the capital of buying a DIEM. 310 DIEM were minted and 70 burned in the week'],
    ])

static = dict(
    built=int(time.time()), dates=dates, months=[k for k in hk],
    monthly=monthly, points=points, weeks=list(weeks.values()), rallies=rallies, venue_ytd=venue_ytd,
    wallets=wallets, exchanges_now=exch_now, stakers=stakers,
    schedule=[dict(date='2026-10-01', rate=2000000, state='on chain'), dict(date='2027-01-05', rate=1800000, state='announced 9 Dec'),
              dict(date='2027-02-05', rate=1500000, state='announced 9 Dec'), dict(date='2027-03-05', rate=1000000, state='announced 9 Dec')],
    rewards_week=dict(window='8 to 15 Dec 2026', rows=[
        dict(what='Rewards claimed', vvv=26150, restaked=57, dex=24, wallet=10, kept=9, note='1,283 addresses; ten claimed 63%'),
        dict(what='Unstaked principal, top 110 wallets', vvv=183009, restaked=26, dex=30, wallet=29, kept=15, note='Requests 497k vs deposits 266k that week; one address made 303k')]),
    supply_2026=dict(vesting_released=round(eb['bal'][ks[0]][ix['SablierV2 : LockupLinear']] - eb['bal'][ks[-1]][ix['SablierV2 : LockupLinear']]),
                     issued=round(M['2026-12-15']['supply'] - M['2026-01-01']['supply']), burned=round(M['2026-12-15']['burned'] - M['2026-01-01']['burned']),
                     to_exchanges=round(sum(eb['bal'][ks[-1]][:n]) - sum(eb['bal'][ks[0]][:n])), staked_change=round(M['2026-12-15']['staked'] - M['2026-01-01']['staked'])),
    team=dict(headline=44, rows=[['LinkedIn public page, 16 Dec 2026', '44 people list Venice.ai; size band 51 to 200'],
                                 ['SiliconANGLE and GeekWire, 1 Jul 2026', 'About 45 staff, up from about 15 a year earlier; six in Seattle; no office'],
                                 ['Greenhouse job board, 15 Dec 2026', '8 entries: Token Engineer, Inference Operations Lead, Staff Engineer Fraud and Abuse, 5 open applications'],
                                 ['Data vendors', 'Estimates from 20 (TrueUp) to 45; not verified']]),
    day_one=dict(
        know=['The next cut is on 5 Jan 2027: 2.0m to 1.8m VVV a year, then 1.5m on 5 Feb and 1.0m on 5 Mar. Staker yield goes from 6.2% to about 3.1%.',
              'Team vesting ends on 27 Jan 2027. Twelve streams hold 590k VVV and pay about 414k a month until then, more than twice emissions; after that vesting is about 16k a month.',
              'Net new supply: about 534k VVV in December, 463k in January, 89k in February, then 50k to 58k a month. Burns would have to double for supply to shrink.',
              'DIEM is at 37,440 of the 40,000 target. A decision on the target comes next.',
              'One wallet has 591k VVV on Morpho against $6.7m borrowed since 20 Nov. It bought more VVV with $3.9m and sent $3.7m to Coinbase. Liquidated near $14.91.',
              'Bids within 2% below the mid of each venue totalled $4.33m (MS-1: median of three snapshots, 17 Dec 2026 23:41 UTC to 18 Dec 00:30 UTC, on 6 spot books, 5 perp books and Base dollar pools; $2.80m on perps in the median snapshot). One-sided futures open interest on Binance, Bybit, OKX, Gate and Hyperliquid (as the venue reports it) was $127.6m at 17 Dec 23:57 UTC at the Coinbase price of $26.08, $101.6m without Gate (MS-8). Over 90 completed UTC days to 15 Dec 2026 VVV moved about twice as much as Bitcoin (volatility 121% against 60% a year, Coinbase daily candles, MARKET-1 and VERIFY-32).',
              'Burns: a bot spent $31,005 a day on average over 30 days of hourly reads to block 71,191,375 (16 Dec 2026), between $24,000 and $57,000 on single days (VERIFY-13, USDC balance and nonce). They covered 57% of issuance in the first half of December, up from 7% in January.'],
        do=['Venice wallets, done from the chain: the owner Safe needs 4 of 6 signers and holds 20.6m VVV; it owns the staking contract, which can be upgraded and alone can mint VVV. The second wallet (8.7m VVV) is also a Safe with the same six signers (3 of 6), so it belongs to Venice. The token and DIEM contracts are not upgradeable.',
            'Baseline before 5 Jan, taken 16 Dec: 32.4m VVV staked (40% of supply net of burns), 8.62m of it locked behind DIEM, top 10 stakers 44.8%. The largest staker is the largest vesting recipient and restakes what vests. Unstake queue and restake rate: HOLDERS-5.',
            'Four weekly numbers and their alarm levels (my proposal): net new supply (now about 120k VVV a week; alarm if above 150k after January); net VVV to exchanges (now +55k in 24 hours; alarm above 250k a week); staked share (40%; alarm below 37%); distance to the Morpho liquidation (37%; alarm below 20%).',
            'Read access, replaced by public data: signers read on chain, the vesting list from Sablier, the burn rule from the Venice blog. The audit is public: Trust Security published two reports (21 Jan and 30 Apr 2025) with 13 findings, all 10 High and Medium marked fixed; Venice\'s own link to it is broken because the auditor moved its site (SECURITY-11).'],
        ask=['Model behind the cuts: Venice states the aim (burns above emissions). No target number is public. Answered since: MODEL-6 and MODEL-12.',
             'Venice wallets: Safe and signers known (see left). Wallet map since: SUPPLY-6 (draft).',
             'Vesting recipients: 15 streams, the team allocation (10m, 25% at launch, the rest to 27 Jan 2027). Investor grant (1.5m) and warrants (5m) are in no stream: ECON-13.',
             'Market maker: the launch plan had 5m VVV for "liquidity deployment"; a February 2025 report says 5.5% went to Wintermute and Kbit. Traced since: MARKET-12, which does not support the 5.5% figure.',
             'Burn rule: stated by Venice ($2, $5, $10 per new subscription; $5 per $100 of credits; plus discretionary). Share of revenue: about 7% in November.',
             'Why people stake (Pro, DIEM, yield): stakers split by size and behaviour since: HOLDERS-5. DIEM serving cost is not public.',
             'Audit: Trust Security, two public reports (21 Jan and 30 Apr 2025). Upgrade right: the 4 of 6 Safe. Upgrade history and source: SECURITY-11, RISK-6.',
             'Next token decision: the DIEM target (37,440 of 40,000) and the 5 Jan cut. Every past decision timed from post to transaction: MODEL-5.']),
    calendar=_calendar(), findings=_findings(), tickets=_tickets(), burn_usd_day=BURN_DAY[0], checks=_checks(), outside=_outside(), work=_work(), contracts=_contracts(), verify=_verify(), private=_private(),
    access=_access(),
    job=[['Token systems and incentive design', 'Design and model token incentive mechanisms, emissions schedules, staking systems, rewards programs, and ecosystem participation frameworks.', 'Emissions fall to 1.0m a year by 5 March. What do stakers do at a 3% yield, and what replaces yield as the reason to stake?', 'The on-chain rate, what each announced step pays, and the staked total at each month start. I have designed nothing and there is no model.', 'partial', 'The model and target behind the cut; what result would stop the March step'],
        ['Token systems and incentive design', 'Partner with leadership on token utility expansion and long-term economic sustainability.', 'What does holding VVV get you that dollars do not, and can burns ever exceed issuance?', 'Access cost by route; all DIEM is at most $13.7m of credit a year; burns covered 7% of issuance in January and 57% in early December. No proposal.', 'partial', 'Burn policy (share of revenue, who executes); usage and serving cost per DIEM'],
        ['Token systems and incentive design', 'Analyze incentive alignment across users, developers, infrastructure providers, partners, and investors.', 'For each of the five groups: what do they hold, what do they earn, and when does selling pay them more than staying?', 'Only stakers and sellers are measured. Developers, infrastructure providers and partners are not mapped. Investor terms are known from press only.', 'none', 'Investor grant and warrant terms; partner and provider token deals; who the vesting recipients are'],
        ['Token systems and incentive design', 'Develop frameworks to measure token velocity, retention, ecosystem health, and participation quality.', 'Which four numbers does Venice report every week, and what level of each is a problem?', 'Raw inputs are live (flows, restake rate for one week, staker concentration). No defined metric, threshold or history.', 'partial', 'Agreement on definitions; staking by user type (Pro access, DIEM, yield)'],
        ['Smart contract and protocol collaboration', 'Work closely with engineering teams to implement token-related smart contracts and integrations.', 'What is the next contract change, who writes it, and who can deploy it?', 'Nothing.', 'none', 'Repository, deployment process, signer list for the owner Safe'],
        ['Smart contract and protocol collaboration', 'Review and contribute to token contract architecture, vesting mechanics, streaming systems, and treasury tooling.', 'Who can change the emission rate, mint, or upgrade staking, and through which keys? What happens when the vesting stream ends?', 'The rate is set by the owner Safe; staking is an upgradeable proxy; the vesting contract fell from 5.15m to 0.60m VVV and runs out in about six weeks. The DIEM burn and re-mint behaviour was reviewed in the handoff. Contract source not read line by line.', 'partial', 'Source and upgrade history; the stream list with recipients and end dates'],
        ['Smart contract and protocol collaboration', 'Partner with external auditors and security teams to validate protocol safety and economic attack resistance.', 'Which economic attacks are open today, and what did the last audit cover?', 'One risk number: 591k VVV of Morpho collateral in one wallet, liquidated near $14.91. Audit reports found and read (Trust Security, 2025).', 'none', 'Audit reports and scope; incident history; the security contact'],
        ['Smart contract and protocol collaboration', 'Support integrations with wallets, exchanges, custody providers, and DeFi protocols where relevant.', 'Where can VVV and staked VVV be held, traded and borrowed against, and which listing or custodian is missing?', 'Exchanges and DeFi are measured (49 venues, 16 exchange wallets, 3 Morpho markets). Wallets and custody providers: nothing.', 'partial', 'Exchange and market maker agreements; which custodians hold VVV for the company and investors'],
        ['Treasury and ecosystem operations', 'Support token treasury operations, emissions tracking, unlock schedules, and reporting.', 'What does Venice hold, what unlocks when, and what did the treasury do this week?', 'Venice wallets, emissions, burns and the vesting balance are tracked live. No per-recipient unlock schedule and no weekly report yet.', 'exists', 'Confirmation of the second Venice wallet (8.7m VVV, inferred); the full unlock schedule'],
        ['Treasury and ecosystem operations', 'Build internal dashboards and monitoring systems for token supply, circulation, liquidity, and governance participation.', 'Can anyone at Venice see supply, circulation and liquidity right now without asking?', 'This desk covers supply, circulation and liquidity every one to five minutes. Governance participation: nothing, and I know of no on-chain vote to measure.', 'exists', 'How token decisions are made today; internal data to join (revenue, usage)'],
        ['Treasury and ecosystem operations', 'Assist with ecosystem grant programs, incentive pilots, and partner distribution models.', 'Who received VVV from the $2.5m Incentive Fund and earlier grants, and did they keep it, stake it or sell it?', 'Nothing measured. The fund announcement (11 Dec) is noted; a credit-reset pilot is an idea in the prep sheet.', 'none', 'Recipient list, amounts and terms; the goal each grant was meant to buy'],
        ['Data, modelling and analytics', 'Create economic simulations and scenario analyses around inflation, staking participation, liquidity, and network growth.', 'If price halves, 20% of stake leaves, or revenue doubles: what happens to yield, net supply, and the depth needed to absorb selling?', 'A static table of the three announced steps. No simulation.', 'none', 'Nothing: this can be built from public data. Revenue and usage inputs would improve it'],
        ['Data, modelling and analytics', 'Evaluate market behavior and protocol performance using on-chain and off-chain data.', 'Who is buying and selling, on which venue, and what moved the price this week?', 'Flows by type every minute, sellers and buyers by wallet, venue share by rally, futures open interest, order-book depth.', 'exists', 'Labels for Coinbase and Bithumb wallets; market maker wallets'],
        ['Data, modelling and analytics', 'Help leadership make informed decisions around governance proposals, incentive changes, and token strategy.', 'What is the next token decision, what are the options, and what would each cost?', 'Nothing tested. The handoff has a one-page DIEM draft; the DIEM target (37,440 of 40,000) is the obvious next decision.', 'none', 'The list of open decisions and who owns each'],
        ['Cross-functional partnership', 'Partner with Product, Strategy, Finance, Legal, and Operations to ensure token programs are operationally executable and compliant.', 'What may Venice say and do with the token, and who has to sign off?', 'Nothing.', 'none', 'The people; legal limits on token statements, grants and buybacks'],
        ['Cross-functional partnership', 'Translate highly technical or economic concepts into clear recommendations for internal stakeholders.', 'Can each finding be said in two sentences with one number?', 'The Simple-questions sheet does this for about 30 questions. Not read by anyone at Venice.', 'partial', 'A reader'],
        ['Cross-functional partnership', 'Support investor, partner, and community conversations related to token design and ecosystem health.', 'What do holders ask most, and what is the true answer to each?', 'Nothing. Grok summaries of community reaction to the cut exist, mostly unverified.', 'none', 'The questions support and community managers actually receive']],
)
# 18 Dec 2026: checked corrections to analysis answers (market review MKT-FIX and its verifier) live in static-corrections.json,
# because the answers are regenerated from the analysis reports on every run. Each entry is an exact text edit on the written
# JSON; a missing old text that is not already corrected stops the build, so a correction is never silently lost.
_txt = json.dumps(static, separators=(',', ':'))
_cf = DESK / 'static-corrections.json'
if _cf.exists():
    for _i, _c in enumerate(json.loads(_cf.read_text())):
        if _c.get('retired'): continue  # its old text was removed from the site (open questions became fix-list items)
        if _c['new'] in _txt: continue  # already fixed upstream in the analysis report
        if _txt.count(_c['old']) != 1: sys.exit(f'static-corrections.json #{_i}: old text found {_txt.count(_c["old"])} times: {_c["old"][:120]}')
        _txt = _txt.replace(_c['old'], _c['new'])
    json.loads(_txt)
out = DESK / 'site' / 'data' / 'static.json'; tmp = out.with_suffix('.tmp'); tmp.write_text(_txt); os.replace(tmp, out)
print('static.json', out.stat().st_size, 'bytes')
print('2026 so far:', static['supply_2026'])
for m in monthly: print(m)
print('venue shares 2026:', [(v['name'], v['share']) for v in venue_ytd[:8]])
for r in rallies: print(r['label'], r['p0'], r['p1'], '$%dm' % (r['total'] / 1e6), 'perp', r['perp'], '%', r['top'])
print([(s['rank'], s['addr'][:8], s['tag']) for s in stakers if s['tag']])
