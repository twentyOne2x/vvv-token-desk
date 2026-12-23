from probe import *
from keccak import keccak256
import os,csv,gzip,math
out=os.environ['OUT']
pool='0xdebaebe5b2729f7d62072b2ea40472d78d2c1626'
def enc(x):return hex(x)[2:].zfill(64)
def read(fn):return json.load(gzip.open(fn))
j=read('books.json.gz')
results=[];raw=[]
with open('quote-calls.json') as f:
 calls=json.load(f)
for c,book in [(j['base'],j['books']['coinbase_spot']['body']),(read('base_pools.json.gz'),read('coinbase_spot.json.gz')['json'])]:
 block=c['block'];p=c['pools'][pool];sp=p['_spacing'];sq=int(p['slot0'].removeprefix('0x')[:64],16);eth=c['eth_usd_chainlink']['answer'];mid=(2**96/sq)**2*eth
 assert p['token0'].endswith(weth[2:])
 bids=sorted([(float(a[0]),float(a[1])) for a in book['bids']],reverse=True);bm=(bids[0][0]+min(float(a[0]) for a in book['asks']))/2
 def ethcall(to,method,*args):
  data='0x'+keccak256(method.encode())[:4].hex()+''.join(map(enc,args))
  matches=[r for r in calls if (r['block'],r['to'],r['method'],r['data'])==(block,to,method,data)]
  if len(matches)!=1: raise ValueError((block,to,method,data))
  raw.append(matches[0])
  r=matches[0]['result']
  return [int(r[i:i+64],16) for i in range(2,len(r),64)]
 def addr(x):return '0x'+enc(x)[-40:]
 def num(k):return int(k.removeprefix('0x')[:64],16)
 def quote(size,fee,band=.20):
  root=sq/2**96;active=num(p['liquidity'])/1e18;target=root/math.sqrt(1-band)
  ticks={int(a):int(b.removeprefix('0x')[64:128],16) for a,b in p['_ticks'].items() if int(a)>p['_tick']}
  left=size*(1-fee);w=0
  for tick in sorted(ticks)+[10**6]:
   dest=min(target,1.0001**(tick/2));assert active>=0 and dest>=root
   use=min((dest-root)*active,left)
   stop=root+use/active if active and use<left+1 and use<(dest-root)*active else dest
   w+=active*(1/root-1/stop)
   left-=use;root=stop
   if left<1e-10 or dest==target:break
   net=ticks[tick];active+=(net-2**256 if net>=2**255 else net)/1e18
  return w*eth,100*(1-(sq/2**96/root)**2),left/(1-fee)
 print(block,mid,bm,sp,flush=True)
 assert ethcall(pool,'slot0()')[0]==sq
 assert ethcall(pool,'liquidity()')[0]==num(p['liquidity'])
 fee=ethcall(pool,'fee()')[0]/1e6
 assert 0<=fee<.1
 bal=ethcall(weth,'balanceOf(address)',int(pool,16))[0]/1e18*eth
 cap=quote(1e9,fee,.02)[0]
 print('fee',fee,'USD WETH balance',bal,'band',cap)
 assert cap<=bal+.01 and abs(cap-({73749502:2516128,71817296:84981}[block]))<1
 for name,days in [('grant_week',7*1.5/6.5),('day',1),('week_20',1.4),('week_50',3.5),('week_80',5.6),('week',7)]:
  size=days*6500000/1095
  left=size;cash=0;last=0
  for pr,n in bids:
   x=min(n,left);cash+=x*pr;left-=x;last=pr
   if left<=0:break
  record=dict(block=block,scenario=name,vvv=size,coinbase_mid=bm,coinbase_mid_value=bm*size,coinbase_gross_usd=cash,unfilled=left,coinbase_avg_discount_pct=100*(1-cash/(bm*(size-left))),coinbase_last_discount_pct=100*(1-last/bm),aero_mid=mid,aero_usd=None,aero_avg_discount_pct=None,aero_last_discount_pct=None)
  a,post,rem=quote(size,fee);record.update(aero_usd=a,aero_avg_discount_pct=100*(1-a/(mid*(size-rem))),aero_last_discount_pct=post,aero_unfilled_at_20pct=rem,aero_fee=fee)
  results.append(record);print(name,*[round(x,3) if x!=None else None for x in list(record.values())[2:]])
with open(out+'/scenarios.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=results[0]);w.writeheader();w.writerows(results)
json.dump(raw,open(out+'/quote-calls.json','w'),indent=2)
