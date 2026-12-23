"""Run python3 replay.py alongside VVV-replay.zip and the unpacked monthly inputs."""
import csv, datetime as dt, gzip, io, json, statistics, zipfile
from collections import defaultdict
from pathlib import Path

START, STEP, NEW, END = 1795305600, 86400, 1797552000, 1797897600
days = list(range(START, END, STEP))
archive = zipfile.ZipFile('VVV-replay.zip')


def utc(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat()[:19] + 'Z'


def rows(name):
    raw = archive.read(name)
    return csv.DictReader(io.StringIO((gzip.decompress(raw) if name.endswith('.gz') else raw).decode()))


def write(name, data):
    with open(name, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=data[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)


def candles(name, extra):
    p = {int(t): float(v[3]) for t, v in json.loads(archive.read(name)).items()}
    for t, v in json.loads(Path(extra).read_bytes()).items():
        assert abs(p.setdefault(int(t), v) - v) < 1e-7
    return p


def dex_prices(token):
    records = json.loads(Path(token + '.json').read_bytes())
    p = {}
    for ts, block, idx, sqrt, value, tx in sorted(records['events']):
        price = (sqrt / 2**96)**(-2 if token == 'vvv' else 2) * 1e12
        assert price == value and ts == 1797585801 + (block - 71977129)//5
        p[ts//60*60] = price
    return p


def recent(p, t):
    return next((p[t-i*60] for i in range(21 if p is base_v else 11) if t-i*60 in p), None)


vvv = candles('deltaCandles.json', 'VVV-USD.json')
eth = candles('ethCandles.json', 'ETH-USD.json')
for token, prices in [('ETH', eth), ('VVV', vvv)]:
    for t, price in json.loads(Path(token+'-USD-check.json').read_bytes()).items():
        assert prices.setdefault(int(t),price)==price
base_v, base_e = dex_prices('vvv'), dex_prices('eth')
for r in csv.DictReader(open('observed.csv')):
    if float(r['volume']) > 0:
        vvv[int(r['ts'])] = float(r['price'])
shares = {r['block']: int(r['p2_lp_venice_liq_safe'])/int(r['p2_lp_supply']) for r in csv.DictReader(open('share.csv'))}
ledger = {int(r['ts']): r for r in csv.DictReader(open('basis.csv'))}
flow = defaultdict(lambda: [0., 0., 0., 0., 0])
for r in rows('flow.csv.gz'):
    t = int(r['ts'])
    if START <= t < NEW and int(r['count']):
        a = ledger.pop(t)
        assert [int(r[k]) for k in ('count','usdc_micro','vvv_wei','weth_wei')] == [
            int(a[k]) for k in ('n','usdc_micro','vvv_wei','weth_wei')], (t, r, a)
        fee = int(a['fee_wei'])
        if int(a['n86']) in (0,int(a['n'])):
            rate = 86 if int(a['n86']) else 30
            assert 0 <= int(a['weth_wei'])*rate//10000-fee < int(a['n'])
        parts = dict(x.split(':') for x in a['fees_by_share_block'].split('|'))
        assert sum(map(int,parts.values())) == fee
        expected = sum(int(v)*shares[k] for k,v in parts.items())
        assert abs(expected-float(a['credit_wei'])) < 1, (a,expected)
        mark = recent(eth, t)
        assert mark, utc(t)
        n = int(a['n'])
        flow[t] = [int(a['usdc_micro'])/1e6, int(a['vvv_wei'])/1e18, float(a['credit_wei'])/1e18*mark, n*.00272, n]
assert not ledger
gas = statistics.mean(float(r['gas_usd']) for r in rows('gas.csv'))
for r in rows('fresh.csv.gz'):
    t = int(r['ts'])//60*60
    if NEW <= t < END:
        mark = recent(eth, t) or recent(base_e, t)
        assert mark, utc(t)
        x = flow[t]
        x[0] += float(r['usd'])
        x[1] += float(r['vvv'])
        x[2] += float(r['weth_fee']) * .9722725927490864 * mark
        x[3] += gas
        x[4] += 1
peers = [r for r in rows('peers.csv') if r['kind']=='sell' and r['partner_bp']=='0' and r['close_bp']]
bp = sum(float(r['close_bp'])*float(r['usd']) for r in peers)/sum(float(r['usd']) for r in peers)
assert len(peers)==26 and round(bp,6)==8.721729
assert sum(x[4] for x in flow.values())==251773 and round(sum(x[0] for x in flow.values()),6)==996252.755001
print('spend, tokens, credit, gas, transactions', [sum(x[i] for x in flow.values()) for i in range(5)])
missing = [t for t in range(START, END, 60) if not recent(vvv,t)]
print('gaps',len(missing),utc(min(missing)),utc(max(missing)),sum(flow.get(t,[0])[0] for t in missing))
print('maximum age, minutes',max(min((t-k)//60 for k in base_v if k<=t) for t in missing))
assert len(missing)==142 and all(recent(base_v,t) for t in missing)
assert sum(flow[t][4] for t in missing if t in flow)==972
traces = []


def simulate(sub, size, lag, phase, pause):
    spend, bot, lp, fuel, n = map(sum,zip(*(flow[t] for t in sub)))
    threshold = size*(1-phase/10)
    amount = basis = times = qty = value = wait = alternate = batches = 0
    waiting = spot_purchase = 0
    for t in sub:
        entry = recent(vvv,t) or recent(base_v,t)
        assert entry, utc(t)
        remaining, bought = flow[t][:2]
        while remaining > 1e-8:
            take = min(remaining, threshold-amount)
            amount += take
            remaining -= take
            basis += take*bought/flow[t][0]
            times += take*t
            spot_purchase += take/entry
            if amount < threshold-1e-7 and (t!=sub[-1] or remaining>1e-8):
                continue
            now = t+lag*60
            price = recent(vvv,now)
            source = 'Coinbase'
            if not price:
                alternate += amount
                if pause:
                    while now < END+600 and now not in vvv:
                        now += 60
                    price = vvv[now]
                    source = 'delayed'
                else:
                    price = recent(base_v,now)
                    source = 'Base'
                assert price, utc(now)
            received = amount*(1-bp/1e4)/price
            qty += received
            value += (received-basis)*price
            wait += now*amount-times
            waiting += spot_purchase*price - amount
            spot_purchase = 0
            batches += 1
            if phase==0 and lag==1 and not pause:
                traces.append(dict(size=size,utc=utc(now),usdc=amount,venue=source,spot=price,actual_vvv=basis,
                                   model_vvv=received,extra_usd=(received-basis)*price))
            amount = basis = times = 0
            threshold = size
    assert amount==0
    return dict(day=utc(sub[0])[:10],size=size,lag=lag,phase=phase,pause=int(pause),buys=n,usd=spend,bot_vvv=bot,
                model_vvv=qty,batches=batches,timing_bp=waiting*10000/spend,alternate_usd=alternate,wait_min=wait/spend/60,
                extra_vvv=qty-bot,extra_usd=value,lp=lp,gas=fuel,net=value-lp+fuel,partner=spend*(1-bp/1e4)*.001)


results = []
for day in days:
    sub = sorted(t for t in flow if day<=t<day+STEP)
    for size in (200,500,1000,2000):
        for lag, pause in ((1,False),(1,True),(5,False)):
            for phase in range(10):
                results.append(simulate(sub,size,lag,phase,pause))
write('monthly-daily.csv',results)
write('monthly-orders.csv',traces)
historical = {(r['day'],int(r['clip']),int(r['phase'])):r for r in rows('six-day.csv') if r['lag']=='1'}
diff = [abs(float(historical[r['day'],r['size'],r['phase']]['extra_burn_usd'])-r['extra_usd'])
        for r in results if not r['pause'] and r['lag']==1 and (r['day'],r['size'],r['phase']) in historical]
print('updated price differences vs six-day archive',len(diff),max(diff))
summaries = []
for size in (1000,500,200,2000):
    for lag,pause in ((1,0),(1,1),(5,0)):
        for phase in range(10):
            sample = [r for r in results if (r['size'],r['lag'],r['phase'],r['pause'])==(size,lag,phase,pause)]
            for label,seg in [('month',sample),('low',sample[:22]),('change',sample[22:23]),
                              ('high',sample[23:]),('six',sample[23:27]+sample[28:])]:
                sums = {k:sum(r[k] for r in seg) for k in ('buys','usd','bot_vvv','model_vvv','extra_vvv','extra_usd','lp','gas','net','batches','alternate_usd','partner')}
                scale = 996252.755001*365/30/sums['usd']
                summaries.append(dict(period=label,size=size,lag=lag,pause=pause,phase=phase,**sums,
                    wait=sum(r['wait_min']*r['usd'] for r in seg)/sums['usd'],positive_days=sum(r['net']>0 for r in seg),
                    annual=sums['net']*scale,before_gas=(sums['net']-sums['gas'])*scale,
                    gross=sums['extra_usd']*scale,with_fee=(sums['net']-sums['partner'])*scale))
write('monthly-summary.csv',summaries)
for r in summaries:
    if r['phase'] or (r['period']!='month' and (r['pause'] or r['lag']!=1 or r['size']!=1000)):
        continue
    a = [s['annual'] for s in summaries if all(r[k]==s[k] for k in ('period','size','lag','pause'))]
    print(r['period'],r['size'],r['lag'],r['pause'],*[round(r[k],2) for k in ('extra_vvv','extra_usd','lp','gas','net','positive_days','wait','alternate_usd','gross','annual')], 'band',round(min(a)),round(statistics.median(a)),round(max(a)))


# Reproduce the earlier study separately with its original price series.
vvv = {int(r['ts']):float(r['spot']) for r in rows('flow.csv.gz')}
vvv.update({int(t):float(v[3]) for t,v in json.loads(archive.read('deltaCandles.json')).items()})
for r in rows('fresh.csv.gz'):
    t = int(r['ts'])//60*60
    if r['cb_close'] and recent(eth,t):
        vvv[t] = float(r['cb_close'])
for day in days[23:27]+days[28:]:
    sub = sorted(t for t in flow if day<=t<day+STEP)
    for size in (200,500,1000,2000):
        for phase in range(10):
            row = simulate(sub,size,1,phase,False)
            prior = historical.pop((row['day'],size,phase))
            assert abs(float(prior['extra_burn_usd'])-row['extra_usd']) < 1e-7
            assert abs(float(prior['batch_vvv'])-row['model_vvv']) < 1e-7
assert not historical
print('The original marks reproduce all 240 one-minute daily comparisons.')
