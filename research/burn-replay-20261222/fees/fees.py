"""Reprice both sides of the second pool fee in the Nov 22–Dec 21 replay."""
import bisect
import csv
import gzip
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay as m

# replay.py finishes with an archived-price comparison. Restore its 30-day price series.
m.vvv = m.candles('deltaCandles.json', 'VVV-USD.json')
m.vvv.update({int(t): v for t, v in json.loads(Path('VVV-USD-check.json').read_bytes()).items()})
for r in csv.DictReader(open('observed.csv')):
    if float(r['volume']) > 0:
        m.vvv[int(r['ts'])] = float(r['price'])

rates = list(json.loads(Path('rate-proof.json').read_bytes()).values())
assert len(rates)==2 and rates[0]==rates[1]
assert [rates[0][k] for k in ('block','before','after','first','second')]==[73849048,30,86,30,86]
blocks = sorted(map(int,m.shares))
assert all(int(r['p1_fee_bps'])==30 for r in csv.DictReader(open('share.csv')))
observed = m.flow
ledgers = {k: defaultdict(lambda: [0,0,0.,0.,0,0.,0.]) for k in ('history','30','86')}
seen = set()
changes = [0,0]
errors = []
with gzip.open('reserves.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        tx = row.pop('tx')
        assert tx not in seen
        seen.add(tx)
        block, log, ts, usd, weth, tokens, end0, end1 = map(int,row.values())
        t = ts//60*60
        assert m.START<=t<m.END and usd>0 and weth>0 and tokens>0
        actual = 30 if block < 70452014 else 86
        changes[int(actual==86)] += 1
        # The pool's Sync is after the output and the WETH fee transfer.
        start0 = end0 - weth + weth*actual//10000
        start1 = end1 + tokens
        assert min(start0,start1)>0
        mark = m.recent(m.eth,t) or m.recent(m.base_e,t)
        share = m.shares[str(blocks[bisect.bisect_right(blocks,block)-1])] if t<m.NEW else .9722725927490864
        for mode, bp in [('history',actual),('30',30),('86',86)]:
            fee = weth*bp//10000
            net = weth-fee
            output = net*start1//(start0+net)
            if bp==actual and output!=tokens and mode=='history':
                errors.append((block,tx,output-tokens))
            record = ledgers[mode][t]
            record[0] += usd
            record[1] += output
            record[2] += fee*share*mark/1e18
            record[4] += 1
            record[5] += fee*mark/1e18
            record[6] += (usd*30//10000)/1e6
print('count by fee',changes,'historical output mismatches',len(errors),errors[:2])
assert len(seen)==251773 and not errors
for mode, ledger in ledgers.items():
    assert set(ledger)==set(observed)
    for t, rec in ledger.items():
        rec[0] /= 1e6
        rec[1] /= 1e18
        rec[3] = observed[t][3]
        assert abs(rec[0]-observed[t][0])<1e-7 and rec[4]==observed[t][4]
        if mode=='history':
            assert abs(observed[t][1]-rec[1])<1e-9 and abs(observed[t][2]-rec[2])<1e-7
        assert ledgers['30'][t][1] >= ledgers['86'][t][1] if mode=='86' else True

daily,summary = [],[]
history = {(r['day'],r['size'],r['lag'],r['phase'],r['pause']):r for r in m.results}
for mode, ledger in ledgers.items():
    m.flow = {t: rec[:5] for t,rec in ledger.items()}
    for d in m.days:
        sub = sorted(t for t in ledger if d<=t<d+m.STEP)
        first, second = [sum(ledger[t][k] for t in sub) for k in (6,5)]
        for size in (200,500,1000,2000):
            for lag,pause in ((1,False),(1,True),(5,False)):
                for phase in range(10):
                    r = m.simulate(sub,size,lag,phase,pause)
                    prior = history[r['day'],size,lag,phase,int(pause)]
                    assert abs(prior['model_vvv']-r['model_vvv'])<1e-8
                    if mode=='history':
                        assert abs(prior['net']-r['net'])<1e-7
                    daily.append(dict(fee=mode, **r, first_fee=first, second_fee=second))
m.write('fee-daily.csv',daily)
groups = defaultdict(list)
for r in daily:
    groups[r['fee'],r['size'],r['lag'],r['pause'],r['phase']].append(r)
for (fee,size,lag,pause,phase),rows in groups.items():
    assert len(rows)==30 and len({r['day'] for r in rows})==30
    def total(k):
        return sum(r[k] for r in rows)
    amounts = {k:total(k) for k in ('buys','usd','bot_vvv','model_vvv','extra_vvv','extra_usd','lp','gas',
                                  'net','partner','first_fee','second_fee','batches','alternate_usd')}
    scale = 365/30
    summary.append(dict(fee=fee,size=size,lag=lag,pause=pause,phase=phase,**amounts,
        mean_wait=sum(r['wait_min']*r['usd'] for r in rows)/total('usd'),
        gross=scale*total('extra_usd'),lost_lp=scale*total('lp'),gas_credit=scale*total('gas'),
        before_gas=scale*(total('extra_usd')-total('lp')),annual=scale*total('net'),
        with_fee=scale*(total('net')-total('partner')),positive_days=sum(r['net']>0 for r in rows)))
m.write('fee-scenarios.csv',summary)
for fee in ledgers:
    for size in (1000,500):
        group = [r for r in summary if (r['fee'],r['size'],r['lag'],r['pause'])==(fee,size,1,0)]
        print('scenario',fee,size)
        for k in ('bot_vvv','extra_vvv','extra_usd','lp','net','first_fee','second_fee','gross','lost_lp',
                  'before_gas','annual','with_fee'):
            values=[r[k] for r in group]
            print(k,*[round(x,3) for x in (values[0],min(values),statistics.median(values),max(values))])
