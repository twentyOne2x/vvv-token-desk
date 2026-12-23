"""Read-only, offline VVV flow and spot-liquidity replay. Python standard library."""
import argparse, json
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
UNIT=10**18
def dec(x): return D(str(x))
def pct(x,y): return D(100)*x/y if y else None
def fmt(x,n=2): return f"{x:,.{n}f}"
def cohort(s):
    out=[]
    for kind in ('stream','direct'):
        entries=s['disposed'][kind]; received=dec(s['received'][kind])
        sold=dec(entries['dex']); labeled=dec(entries.get('cex',0)); inferred=dec(entries.get('cex_deposit',0))
        out.append((kind,received,sold,labeled,inferred))
    return out
def supply(week,burn_mult):
    vest=dec(week['vesting_forward_vvv'])+dec(week['program_vvv'])
    m=dec(week['emitted_vvv']); b=dec(week['burned_vvv_assumed'])*burn_mult
    return vest,m,b,m-b,vest+m-b
def dex(pool,q):
    # Aerodrome volatile Basic pool. Actual implementation floors fee, then output.
    if q<0: raise ValueError("negative amount")
    if not q: return None
    wi=int(q*UNIT);x,y=int(pool['vvv_wei']),int(pool['weth_wei'])
    if wi<1: raise ValueError("smaller than one token base unit")
    net=wi-wi*pool['fee_bps']//10000
    out=net*y//(x+net)
    return dec(out)/UNIT, (1-dec(out)*x/dec(wi*y))*100
def cex(book,q):
    if q<0:raise ValueError("negative amount")
    if not q:return 'not applicable'
    mid=dec(book['mid']);bids=[(dec(p),dec(size)) for p,size in book['top_bids']]
    rem=q;value=D(0)
    for p,size in bids:
        filled=min(size,rem);value+=filled*p;rem-=filled
        if not rem:return fmt((1-value/q/mid)*100,3)+'% exact vs mid'
    # Summary is quote notional; conservative capacity floors/ceilings in base units.
    # Subtract/add half a cent because the source rounded notionals to cents.
    for b in (50,100,200):
        quote=dec(book['bid_quote_usd_by_bps'][str(b)])
        if q<=(quote-D('.005'))/bids[0][0]:return 'within '+fmt(D(b)/100,1)+'% of mid'
    hi=(dec(book['bid_quote_usd_by_bps']['200'])+D('.005'))/(mid*D('.98'))
    if q>hi:return 'exceeds observed 2% band'
    return 'indeterminate at 2% boundary'
def report(s,shares,burn_mult):
    if burn_mult<0 or any(not 0<=b<=10000 for b in shares):raise ValueError("nonnegative burn multiple and CEX bps in [0,10000] required")
    print('# Venice vesting stress replay\n')
    print('Historical FIFO attribution: the evidence table counts VVV input, not amounts received. Named counterassets are archive labels, not independently verified fills. CEX labels indicate routed transfers, not sales.\n')
    print('| cohort | received VVV | DEX-classified | directly labeled CEX | inferred deposit forwards |')
    print('|---|---:|---:|---:|---:|')
    for k,r,d,c,i in cohort(s):
        print(f'| {k} | {fmt(r,0)} | {fmt(d,0)} ({fmt(pct(d,r))}%) | {fmt(c,0)} | {fmt(i,0)} |')
    print('\n| DEX input by evidence (VVV) | named asset, no archive inference flag | inferred venue/ETH leg | unresolved evidence | USDC-labeled input (across grades) |')
    print('|---|---:|---:|---:|---:|')
    for k in ('stream','direct'):
        g=s['trade_evidence']['by_grade'][k]; usd=s['trade_evidence']['by_asset'][k]['USDC']
        print('| '+k+' | '+' | '.join(fmt(dec(g.get(t,0)),0) for t in ('recorded proceeds','inferred venue or ETH leg','unresolved counterasset'))+' | '+fmt(dec(usd),0)+' |')
    print('\n12 weeks beginning Dec 21, 2026. Units: VVV. Vesting is released existing stock; all released units are offered in this stress. No sale assumed for separate emissions. Burn multiple:',burn_mult,'× archived trailing-rate assumption.\n')
    print('| week UTC | unlock offered | emission | economic burn | effective supply change | unlock + effective change |')
    print('|---|---:|---:|---:|---:|---:|')
    total=[D(0)]*5
    for w in s['weekly']:
        row=supply(w,burn_mult);total=[a+b for a,b in zip(total,row)]
        print('| '+w['week_start_utc']+' | '+' | '.join(fmt(x,0) for x in row)+' |')
    print('| **Total** | '+' | '.join(fmt(x,0) for x in total)+' |')
    print('\nGross offered is not post-burn or post-mint net, nor proof of actual fills. Effective supply excludes inaccessible sink balances; it is not raw ERC-20 totalSupply. Economic burns need not represent buy orders in that period.\n')
    print('First full week. Each row independently replays one static 2026-12-16 12:41:50 UTC snapshot; a daily portion is an equal seven-day pacing assumption, not live/executable daily liquidity. One Coinbase USD book and one Aerodrome Basic VVV/WETH pool only. DEX cost includes measured pool fee, vs pre-trade no-fee pool spot; CEX uses its own mid and excludes account fees.\n')
    print('| placement | CEX share | VVV to CEX | Coinbase only | VVV to DEX | DEX avg shortfall |')
    print('|---|---:|---:|---|---:|---:|')
    for days in (7,1):
        for b in shares:
            q=supply(s['weekly'][0],burn_mult)[0]/days;c=q*b/10000;d=q-c;quote=dex(s['pool'],d)
            print('| '+('1/7 week' if days==7 else 'week at once')+f' | {b/100:g}% | {fmt(c,0)} | {cex(s["cex"],c)} | {fmt(d,0)} | '+(fmt(quote[1],2)+'%' if quote else 'n/a')+' |')
def validate(s):
    w=s['weekly']; assert len(w)==12 and all(date.fromisoformat(w[i]['week_start_utc'])==date.fromisoformat(w[0]['week_start_utc'])+timedelta(days=i*7) for i in range(len(w)))
    assert s['recipients']==38 and s['streams']==41 and all(sum(map(dec,s['disposed'][k].values()))<=dec(s['received'][k]) for k in ('stream','direct'))
    for week in w:
        for mult in map(D,('0','1','2')):
            v,m,b,n,f=supply(week,mult);assert n==m-b and f==v+n and v==supply(week,D(0))[0]
    for size,out in s['pool']['checks_weth_wei'].items():assert int(dex(s['pool'],D(size))[0]*UNIT)==int(out)
    assert 'exact' in cex(s['cex'],D(1)) and 'exceeds' in cex(s['cex'],D(10**8)) and dex(s['pool'],D(1000))[1]>dex(s['pool'],D(1))[1]
    for k in ('direct','stream'):
        for summary in s['trade_evidence'].values():assert abs(sum(map(dec,summary[k].values()))-dec(s['disposed'][k]['dex']))<D('0.000001')
    trace=s['receipts']; assert len(trace)==3 and len(trace[0]['legs'])==2 and all(r['legs'] for r in trace)
    assert any(l['token']==s['asset'] and l['base_units']==str(500*UNIT) and l['sender']==trace[0]['wallet'] for l in trace[0]['legs'])
    assert any(l['token']=='0x833589fcd6edb6e08f4c7c32d4f71b54bda02913' and l['base_units']=='7482184280' and l['receiver']==trace[0]['wallet'] for l in trace[0]['legs'])
    assert len(trace[2]['legs'])==1 and trace[2]['legs'][0]['sender']==trace[2]['wallet']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=Path(__file__).with_name('snapshot.json'));p.add_argument('--cex-bps',default='0,5000,8000,10000');p.add_argument('--burn-multiple',type=D,default=D(1));a=p.parse_args();s=json.loads(a.input.read_text());validate(s);report(s,[int(x) for x in a.cex_bps.split(',')],a.burn_multiple)
