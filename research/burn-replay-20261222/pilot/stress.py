"""Dec 22 pilot sensitivities. Python 3.11+, fee-scenarios.csv, monthly-orders.csv, VVV-replay.zip."""
import csv, io, zipfile, statistics
from pathlib import Path

def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))

def save(name, rows):
    with open(name,'w',newline='') as f:
        w=csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def clean(rows):
    return [r for r in rows if r['kind']=='sell' and r['partner_bp']=='0' and r['close_bp'] and r['api_match']=='1']

def rate(rows, field='close_bp'):
    return sum(float(r['usd'])*float(r[field]) for r in rows)/sum(float(r['usd']) for r in rows)

with zipfile.ZipFile('VVV-replay.zip') as archive:
    peers=clean(csv.DictReader(io.StringIO(archive.read('peers.csv').decode())))
assert len(peers)==26 and len({r['uid'] for r in peers})==26
base=rate(peers)
assert abs(base-8.721729036831476)<1e-8
scale=365/30
cases=read('fee-scenarios.csv')
orders=read('monthly-orders.csv')
out=[]
for size in [1000,500]:
    sample=peers if size==1000 else clean(read('smaller.csv'))
    assert all(size*.75<=float(r['usd'])<=size*1.25 for r in sample)
    assert len({(r['tx'],r['uid']) for r in sample})==len(sample)
    owners={r['owner'] for r in sample}
    loo=[rate([r for r in sample if r['owner']!=o]) for o in sorted(owners)] if len(owners)>1 else []
    prices=[float(r['close_bp']) for r in sample]
    rates={'base':base, 'plus25bp':base+25, 'plus50bp':base+50}
    if prices:
        rates.update(sample=rate(sample), omit_best=rate(sorted(sample,key=lambda r:float(r['close_bp']))[1:]), prior=rate([r for r in sample if r['prior_bp']], 'prior_bp'),
                     p90=sorted(prices)[(9*len(prices)-1)//10], worst=max(prices))
    if loo:
        rates.update(drop_best_owner=max(loo), drop_worst_owner=min(loo))
    print(size,'fills',len(sample),'owners',len(owners),'days',len({r['utc'][:10] for r in sample}),rates)
    tickets=[r for r in orders if int(r['size'])==size]
    for r in cases:
        if int(r['size'])!=size or r['pause']!='0': continue
        usd=float(r['usd'])
        assert abs(usd-996252.755001)<1e-6 and int(r['buys'])==251773
        credit=float(r['lost_lp'])
        vvv=float(r['model_vvv'])
        start=float(r['bot_vvv'])
        margin=float(r['before_gas'])
        assert abs(margin-(float(r['gross'])-credit))<1e-6
        for label,bp in rates.items():
            for fee in (0,10):
                fraction=(1-bp/1e4)*(1-fee/1e4)
                gross=float(r['gross'])+usd*scale*(fraction-(1-base/1e4))
                # Break-even total mark shortfall, inclusive of partner fee. No old gas credit.
                cutoff=base+margin/(usd*scale)*1e4
                net=gross-credit
                if label=='base':
                    assert abs(net+float(r['gas_credit'])-float(r['with_fee' if fee else 'annual']))<1e-6
                out.append(dict(pool_bp=r['fee'],size=size,lag=r['lag'],phase=r['phase'],scenario=label,
                    fill_bp=bp,partner_bp=fee,break_even_total_bp=cutoff,extra_vvv_30d=vvv*fraction/(1-base/1e4)-start,
                    extra_vvv_value_yr=gross,pool_income_given_up_yr=credit,difference_no_gas_yr=net,
                    difference_full_gas_yr=net+float(r['gas_credit'])))
        if (r['fee'],r['phase'],r['lag'])==('86','0','1'):
            # Stress persistent misses through month-end. No partials or resubmission.
            assert len(tickets)==int(r['batches'])
            assert abs(sum(float(t['model_vvv']) for t in tickets)-vvv)<1e-7
            assert abs(sum(float(t['usdc']) for t in tickets)-usd)<1e-6
            misses=[]
            for step in (100,50,20):
                for i in range(step):
                    left=sum(float(t['usdc']) for t in tickets[i::step])
                    missed=sum(float(t['model_vvv']) for t in tickets[i::step])
                    misses.append(dict(size=size,every=step,offset=i,orders=len(tickets),failed=len(tickets[i::step]),
                        idle_usdc=left,spent_usdc=usd-left,vvv_received=vvv-missed,bot_vvv=start,
                        extra_vvv_30d=vvv-missed-start))
                vals=[t for t in misses if t['every']==step]
                for k in ('idle_usdc','extra_vvv_30d'):
                    nums=[t[k] for t in vals]
                    print(size,step,k,min(nums),max(nums))
            save(f'missed-{size}.csv',misses)
save('pilot-costs.csv',out)
for size in (1000,500):
    for label in ('base','sample','plus25bp','plus50bp','prior','p90','drop_best_owner'):
        for fee in (0,10):
            group=[r for r in out if r['pool_bp']=='86' and r['size']==size and r['scenario']==label and r['partner_bp']==fee and r['lag']=='1']
            if not group:continue
            assert len(group)==10
            print(size,label,fee,*[(k,round(min(r[k] for r in group),2),round(max(r[k] for r in group),2)) for k in
                ('break_even_total_bp','difference_no_gas_yr','extra_vvv_value_yr','extra_vvv_30d')])
