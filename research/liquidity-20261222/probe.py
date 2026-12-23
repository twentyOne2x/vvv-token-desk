import urllib.request as u,json,sys,time,concurrent.futures as cf
hs=['https://base.gateway.tenderly.co','https://base-rpc.publicnode.com','https://base.drpc.org','https://base.api.pocket.network','https://mainnet.base.org','https://base.meowrpc.com']
vvv='0xacfe6019ed1a7dc6f7b508c02d1b04ec88cc21bf'
lp='0xb3c89592d84ae6adb6a1aa41515ac14ec822b175'
bot='0xe3157fc487c8d17bc4e7dc09c8186df657f682e7'
safe='0x35fb3b67c57849bf57eb24b061eef0b5e560dc57'
weth='0x4200000000000000000000000000000000000006'
usdc='0x833589fcd6edb6e08f4c7c32d4f71b54bda02913'
pool='0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce'
gp='0x9008d19f58aabd9ed0d60971565aa8510560ab41'
tr='0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
def pad(a):return '0x'+a[2:].zfill(64)
def call(h,m,p):
 j=json.loads(u.urlopen(u.Request(h,data=json.dumps(dict(jsonrpc='2.0',id=1,method=m,params=p)).encode(),headers={'Content-Type':'application/json','User-Agent':'VVVdesk/1'}),timeout=14).read())
 if 'error' in j:raise Exception(str(j['error'])[:150])
 return j['result']
def logs(h,a,b,addr,t):return call(h,'eth_getLogs',[dict(fromBlock=hex(a),toBlock=hex(b),address=addr,topics=t)])
if __name__=='__main__':
 def test(h):
  try:
   b=int(call(h,'eth_blockNumber',[]),16);print(h,b,len(logs(h,b-100000,b,[vvv,weth,usdc],[tr,pad(lp)])))
  except Exception as e:print(h,str(e))
 with cf.ThreadPoolExecutor(5) as ex:list(ex.map(test,hs))
