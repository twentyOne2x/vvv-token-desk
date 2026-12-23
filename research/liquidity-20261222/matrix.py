from probe import *
import os,gzip,csv,collections,datetime as dt
from decimal import Decimal as D
out=os.environ['OUT']
def read(p):return list(csv.DictReader(gzip.open(p,'rt')))
def write(k,r):
 with open(out+'/'+k+'.csv','w') as f:w=csv.DictWriter(f,fieldnames=r[0]);w.writeheader();w.writerows(r)
def day(t):return dt.datetime.fromisoformat(t[:10]).date()
rec={x['tx']:x for x in map(json.loads,gzip.open('routes.ndjson.gz','rt'))}
people=read('recipient-summary.csv.gz');lots=read('fifo-lots.csv.gz');legs=read('dex-counterlegs.csv.gz')
assert len(people)==38 and len(rec)==603
dex={'0xf4d97f2da56e8c3098f3a8d538db630a2606a024':'DIEM',usdc:'USDC',weth:'WETH','0xcbb7c0000ab88b473b1f5afd9ef808440eed33bf':'cbBTC','0xfde4c96c8593536e31f229ea8f37b2ada2699bb2':'USDT'}
ix=collections.defaultdict(set)
for x in legs:ix[x['recipient'],x['tx'],x['destination']].add(x['asset_back'])
rows=[];agg=collections.defaultdict(collections.Counter)
pools={'0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce':'Aero Basic WETH','0x7ec6c9d993d9832aa654593f2dbc21303650bc6c':'Aero Slipstream WETH',gp:'CoW Settlement'}
for x in lots:
 a=x['recipient'];kind=x['lot_kind'];cat=x['class'];v=D(x['vvv']);tx=x['tx'];dest=x['destination']
 if kind not in ('direct','stream'):continue
 z=agg[a];z[cat]+=v;z[kind+'_'+cat]+=v
 if cat not in ('dex','cex','cex_deposit'):continue
 r=rec[tx]
 es=r['events'];xfer=[e for e in es if e[2]=='transfer']
 qty=sum(int(e[5]) for e in xfer if e[0]==vvv and e[3]==a and e[4]==dest)
 pays={dex[e[0]] for e in xfer if e[4]==a and e[3]!=a and int(e[5])>0 and e[0] in dex}
 swap=any(e[2] in ('0xd78ad95f','0xc42079f9','0xb3e27736','0x40e9cecb','0xa07a543a') for e in es)
 if cat=='dex':
  route=pools.get(dest,'Other DEX or router');match=bool(qty>0 and swap and pays)
  if match:z['matched_dex']+=v;z[kind+'_matched_dex']+=v
  if match and 'USDC' in pays:z['usdc_dex']+=v;z[kind+'_usdc_dex']+=v
 else:route='Coinbase label' if cat=='cex' else 'Likely Coinbase forwarder';match=False
 rows.append(dict(utc=x['out_ts_utc'],recipient=a,source=kind,tag=cat,vvv=v,first_hop=dest,route=route,block=r['block'],tx=tx,receipt_out_vvv=D(qty)/10**18,return_assets='|'.join(sorted(pays)),swap_or_trade_event=int(swap),same_wallet_dex_evidence=int(match),archived_return_asset='|'.join(sorted(ix[a,tx,dest])),link='https://basescan.org/tx/'+tx))
print('first hop receipt check',len(rows),len(set(i['tx'] for i in rows)),sum(i['receipt_out_vvv']==0 for i in rows),sum(i['vvv'] for i in rows if i['receipt_out_vvv']==0))
bykey=collections.Counter()
for r in rows:bykey[r['recipient'],r['tx'],r['first_hop']]+=r['vvv']
print('overallocations',[i['tx'] for i in rows if bykey[i['recipient'],i['tx'],i['first_hop']]>i['receipt_out_vvv']+D('.00001')][:4])
write('route-lots',sorted(rows,key=lambda i:i['utc']))
top=max(agg,key=lambda a:agg[a]['stream_dex'])
print('top',top,agg[top]['stream_dex'])
wallet=[]
for i in people:
 a=i['recipient'];z=agg[a];cex=z['cex']+z['cex_deposit'];b=('both' if cex else 'DEX only') if z['dex'] else ('exchange only' if cex else 'neither')
 wallet.append(dict(address=a,source_grade=i['grade'],stream_received=i['received_stream_vvv'],upfront_received=i['received_direct_vvv'],observed_route=b,dex=z['dex'],dex_with_swap_and_return=z['matched_dex'],dex_with_swap_and_USDC=z['usdc_dex'],coinbase_label=z['cex'],forwarder_inferred=z['cex_deposit'],staked_from_lots=i['vesting_lots_staked_vvv'],passed_on=z['passed'],unknown=z['unknown'],**{s+'_'+k:z[s+'_'+k] for s in ('stream','direct') for k in ('dex','matched_dex','usdc_dex','cex','cex_deposit')},link='https://basescan.org/address/'+a))
print(collections.Counter(i['observed_route'] for i in wallet))
write('38-recipients',sorted(wallet,key=lambda i:-i['dex']-i['coinbase_label']-i['forwarder_inferred']))
results=[]
for name,source in [('all',rows),('streams',[r for r in rows if r['source']=='stream']),('upfront',[r for r in rows if r['source']=='direct']),('streams_ex_top',[r for r in rows if r['source']=='stream' and r['recipient']!=top]),('top_stream',[r for r in rows if r['source']=='stream' and r['recipient']==top])]+[(str(d)+'d',[r for r in rows if (dt.date(2026,12,16)-day(r['utc'])).days<d]) for d in (30,90,180)]:
 def sumv(r):return round(float(sum(i['vvv'] for i in r)),3)
 d=[i for i in source if i['tag']=='dex'];l=[i for i in source if i['tag']=='cex'];c=[i for i in source if i['tag']=='cex_deposit'];m=[i for i in d if i['same_wallet_dex_evidence']];w=[i for i in m if 'USDC' in i['return_assets']]
 ans=dict(window=name,dex_n=len({i['recipient'] for i in d}),cex_n=len({i['recipient'] for i in l+c}),dex=sumv(d),matched=sumv(m),usdc=sumv(w),coinbase=sumv(l),forward=sumv(c),aero_basic=sumv([i for i in d if i['route']=='Aero Basic WETH']),aero_slip=sumv([i for i in d if i['route']=='Aero Slipstream WETH']))
 print(ans);results.append(ans)
write('breakdown',results)
for c in ['dex','cex','cex_deposit']:
 s=[r for r in rows if r['tag']==c];v=collections.Counter()
 for i in s:v[i['tx']]+=i['vvv']
 print(c,len(v),len(set(r['first_hop'] for r in s)),v.most_common(1))
assert all(i['receipt_out_vvv']>0 and bykey[i['recipient'],i['tx'],i['first_hop']]<=i['receipt_out_vvv']+D('.00001') for i in rows)
