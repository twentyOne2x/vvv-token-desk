from probe import *
import os,gzip,csv,hashlib,collections
out=os.environ['OUT']
data=list(csv.DictReader(gzip.open('fifo-lots.csv.gz','rt')))
todo={r['tx'] for r in data if r['lot_kind'] in ('direct','stream') and r['class'] in ('dex','cex','cex_deposit')}
print('targeted',len(todo))
hosts=['https://base-mainnet.public.blastapi.io','https://base-rpc.publicnode.com','https://base.gateway.tenderly.co','https://mainnet.base.org']
def batch(h,method,arr):
 try:
  req=[dict(jsonrpc='2.0',method=method,params=p,id=i) for i,p in enumerate(arr)]
  raw=u.urlopen(u.Request(h,data=json.dumps(req).encode(),headers={'Content-Type':'application/json','User-Agent':'VVVdesk/1','Accept-Encoding':'gzip'}),timeout=14).read()
  if raw[:2]==b'\x1f\x8b':raw=gzip.decompress(raw)
  return [r['result'] for r in json.loads(raw) if isinstance(r,dict) and r.get('result')]
 except Exception as e:
  err[str(e)[:55]]+=1;return []
err=collections.Counter()
def small(r,h):
 if r['status']!='0x1' or int(r['blockNumber'],16)>71171549:return
 t=dict(tx=r['transactionHash'],block=int(r['blockNumber'],16),blockHash=r['blockHash'],sender=r['from'],to=r['to'],events=[],source=h,receipt_hash=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest())
 for l in r['logs']:
  topics=l['topics']
  if not topics:continue
  if topics[0]==tr and len(topics)==3:t['events'].append([l['address'],int(l['logIndex'],16),'transfer','0x'+topics[1][-40:],'0x'+topics[2][-40:],str(int(l['data'],16))])
  elif topics[0][2:10] in ['d78ad95f','c42079f9','b3e27736','40e9cecb','a07a543a','7fcf532c','8b3e96f2']:t['events'].append([l['address'],int(l['logIndex'],16),topics[0][:10]])
 return t
def get(job):
 h,keys=job;rows=batch(h,'eth_getTransactionReceipt',[[x] for x in keys]);time.sleep(.4);return [small(r,h) for r in rows if r['transactionHash'] in todo]
hosts=[x for x in hosts if '0x2105' in batch(x,'eth_chainId',[[]])];print(hosts)
with gzip.open(out+'/routes.ndjson.gz','wt') as f,cf.ThreadPoolExecutor(3) as ex:
 for n in (8,6,5,4):
  if not todo or not hosts:break
  arr=sorted(todo);jobs=[(hosts[i//n%len(hosts)],arr[i:i+n]) for i in range(0,len(arr),n)]
  good=collections.Counter()
  for got in ex.map(get,jobs):
   for t in got:
    if t and t['tx'] in todo:
     todo.remove(t['tx']);print(json.dumps(t,separators=(',',':')),file=f);good[t['source']]+=1
  print(len(todo),good,err.most_common(3));hosts=[k for k in good] or hosts
 if 0<len(todo)<65:
  for tx in sorted(todo):
   for h in hosts:
    try:
     t=small(call(h,'eth_getTransactionReceipt',[tx]),h)
     if t and t['tx']==tx:todo.remove(tx);print(json.dumps(t,separators=(',',':')),file=f);break
    except Exception:time.sleep(.35)
   time.sleep(.28)
json.dump(sorted(todo),open(out+'/missing.json','w'));print(len(todo),'missing')
