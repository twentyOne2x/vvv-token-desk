import os,json,gzip,sys,csv,hashlib,time,concurrent.futures as cf,datetime as dt
import snapshot as S,depth_lib as L
from probe import call
out=os.environ['OUT']
def fetch(kurl):
 k,url=kurl;c,b,t=S.http(url,timeout=10)
 try:d=json.loads(b)
 except:d=None
 return k,dict(code=c,url=url,hash=hashlib.sha256(b).hexdigest(),t=t,body=d)
def capture():
 pools=[p for p in L.POOLS if p[3]!=L.DIEM]
 for h in ['https://base-mainnet.public.blastapi.io','https://base-rpc.publicnode.com','https://base.gateway.tenderly.co']:
  try:
   if call(h,'eth_chainId',[])!='0x2105':continue
   c=L.read_pools(pools,urls=[h]);print(c['block'],c['block_time'],len(c['pool_meta']),h)
   c['blockhash']=call(h,'eth_getBlockByNumber',[hex(c['block']),False])['hash'];return c
  except Exception as e:print(h,str(e)[:100])
 return None
keys=[x for x in S.CEX if x[3:5]==('spot','core')]
with cf.ThreadPoolExecutor(5) as ex:
 fut=ex.submit(capture);books=dict(ex.map(fetch,[(x[0],x[5]) for x in keys]+S.FX));c=fut.result()
with gzip.open(out+'/books.json.gz','wt') as f:json.dump(dict(books=books,base=c),f)
print([(k,b['code']) for k,b in books.items()])
def body(k):return books[k]['body']
try:usdt=float(body('fx_kraken_usdt')['result']['USDTZUSD']['c'][0])
except:usdt=1;print('USDT par proxy')
fx={'USD':1,'USDT':usdt,'USDC':1}
try:fx['KRW']=usdt/float(body('fx_upbit_krw_usdt')[0]['trade_price'])
except:pass
vref=None;rows=[]
for k,v,m,kind,_,url,lim,_ in keys:
 try:
  bids,asks,ccy=L.parse_book(k,body(k));mid=(max(b[0] for b in bids)+min(a[0] for a in asks))/2
  if k=='coinbase_spot':vref=mid
  sums,reach=L.band_sums(bids,asks,mid)
  for b in L.BANDS:
   rows.append([books[k]['t'],'CEX',v,m,b*100,mid*fx[ccy],sums[b]['bid'][0]*fx[ccy],int(reach['bid']<b),url])
 except Exception as e:print(k,str(e)[:70])
if c:
 eth=c['eth_usd_chainlink']['answer']
 try:btc=float(body('fx_coinbase_btc')['price'])
 except:btc=None
 def usd(q,p):return {L.USDC:1,L.USDT:usdt,L.WETH:eth,L.CBBTC:btc}[q]
 for a in c['pool_meta']:
  try:
   res=L.pool_depth(c,a['address'],usd,vref)
   for x in res['rows']:
    if x['side']=='bid':rows.append([dt.datetime.fromtimestamp(c['block_time'],dt.timezone.utc).isoformat(),'DEX','Base',a['name'],x['band']*100,res['vvv_price_usd'],x['depth_usd'],int(x['truncated']),a['address']])
  except Exception as e:print(a['name'],str(e)[:100])
with open(out+'/markets.csv','w') as f:
 w=csv.writer(f);w.writerow(['utc','type','venue','market','band_pct','mid_usd','bid_usd','truncated','source']);w.writerows(rows)
for k in ('DEX','CEX'):
 for b in [2,5,10,20]:
  r=[x for x in rows if x[1]==k and x[4]==b];print(k,b,len(r),sum(x[6] for x in r),sum(x[7] for x in r))
print([(x[2],x[3][:24],round(x[6])) for x in rows if x[4]==2])
