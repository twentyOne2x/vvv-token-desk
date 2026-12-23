"""Recover the public-data subset of three existing Venice worker packets. Read-only."""
import argparse, csv, gzip, hashlib, json, urllib.request
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path

TOKEN="0xacfe6019ed1a7dc6f7b508c02d1b04ec88cc21bf"
WETH="0x4200000000000000000000000000000000000006"
POOL="0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce"
STAMP="2026-12-16T12:41:50.099Z"
BLOCK=71172676
BLOCK_HASH="0xe95e53d67f81662a98b5f981a58cccb56f288da189a1ac57e64ca6f9c0129566"
TRANSFER="0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
EXAMPLES=[("DEX: upfront, USDC proceeds","0x6009eda1f72ffee9cd6d3d6fe9a339ca7e7914dadbed70d40992280639b2d885","0x0792b96ab761071a9ff00913a41f2a599040e2ba"),("DEX: stream, token proceeds","0x8b25d4e755f16e7c3d54ec01e4ad7deeff859436643cda234c165bf1da96dc08","0x0fba70a40c2e8a062e0db86bb9dd661bd3f5793a"),("CEX-labeled transfer: stream","0xedcc975327be555755c146007daaeb87b8325a6d8af58f44f9e54847ae906e56","0xa4fcafd97284935aebac69cd2a7c8eff179118ed")]
def filehash(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''): h.update(chunk)
    return h.hexdigest()
def rpc(method,params):
    req=urllib.request.Request('https://mainnet.base.org',data=json.dumps(dict(jsonrpc="2.0",id=1,method=method,params=params)).encode(),headers={"Content-Type":"application/json","User-Agent":"read-only-venice-research/1"})
    with urllib.request.urlopen(req,timeout=30) as f: r=json.load(f)
    if "result" not in r: raise ValueError(f"{method}: {r.get('error')}")
    return r["result"]
def call(addr,data): return rpc("eth_call",[{"to":addr,"data":data},hex(BLOCK)])
def readcsv(p):
    with p.open() as f:return list(csv.DictReader(f))
# Retain the immutable snapshot's legacy JSON grade keys. These labels
# classify VVV *input* rows, not execution evidence or counterasset amounts.
RECORDED = "recorded proceeds"
INFERRED = "inferred venue or ETH leg"
UNRESOLVED = "unresolved counterasset"
UNKNOWN_ASSET = "UNSPECIFIED"
ASSET_DISPLAY = {"CBBTC": "cbBTC"}
ROUTER = "router: vvv reached a labelled pool in the same tx"
SWAP_INFERENCE = "unlabelled contract paid another asset back in the same tx (swap, inferred)"
ETH_INFERENCE = "inference: weth unwrapped in the same tx, eth sent by internal call"
NO_INFERENCE_NOTES = {"measured", f"{ROUTER}; measured"}
ETH_ONLY_NOTES = {
    ETH_INFERENCE,
    f"{ROUTER}; {ETH_INFERENCE}",
    f"{SWAP_INFERENCE}; {ETH_INFERENCE}",
}
SWAP_INFERENCE_NOTE = f"{SWAP_INFERENCE}; measured"


def counterleg_key(row):
    return tuple(row[key].strip().lower() for key in ("recipient", "tx", "destination"))


def counterleg_grade(matches):
    """Treat unsupported, missing or conflicting annotations as unresolved."""
    if len(matches) == 1:
        asset, note = next(iter(matches))
        if asset and asset != UNKNOWN_ASSET:
            if note in NO_INFERENCE_NOTES:
                return ASSET_DISPLAY.get(asset, asset), RECORDED
            if note == SWAP_INFERENCE_NOTE or (note in ETH_ONLY_NOTES and asset == "ETH"):
                return ASSET_DISPLAY.get(asset, asset), INFERRED
    return UNKNOWN_ASSET, UNRESOLVED


def breakdown(lots, classifications):
    """Count FIFO input rows once each; identical annotations do not multiply them."""
    ix = defaultdict(set)
    for row in classifications:
        # DictReader returns None for missing trailing CSV cells.
        asset = (row.get("asset_back") or "").strip().upper()
        note = (row.get("note") or "").strip().lower()
        ix[counterleg_key(row)].add((asset, note))
    amounts = defaultdict(lambda: defaultdict(D))
    grades = defaultdict(lambda: defaultdict(D))
    for lot in lots:
        kind = lot["lot_kind"]
        if kind not in ("direct", "stream") or lot["class"] != "dex":
            continue
        token, grade = counterleg_grade(ix.get(counterleg_key(lot), set()))
        amount = D(lot["vvv"])
        if not amount.is_finite() or amount <= 0:
            raise ValueError("FIFO DEX lot must be a positive finite input amount")
        amounts[kind][token] += amount
        grades[kind][grade] += amount
    return {
        label: {kind: {key: str(amount) for key, amount in group.items()} for kind, group in total.items()}
        for label, total in (("by_asset", amounts), ("by_grade", grades))
    }

def collect(root):
    def data(area):
        return root/f"owner-venice-desk-{area}-ax"/"scratch/vd/tickets"/("OWNER-VENICE-DESK-"+area.upper())/"data"
    s,cal,m=data('supply-3'),data('supply-8'),data('market-7')
    sourcefiles={"SUPPLY-3/fifo-lots.csv":s/"fifo-lots.csv","SUPPLY-3/recipient-summary.csv":s/"recipient-summary.csv","SUPPLY-8/calendar-weekly.csv":cal/"calendar-weekly.csv","MARKET-7/books.csv.gz":m/"books.csv.gz","MARKET-7/book-samples.csv.gz":m/"book-samples.csv.gz"}
    sums=defaultdict(lambda:defaultdict(D))
    for a in readcsv(s/"fifo-lots.csv"):
        if a["lot_kind"] in ("direct","stream"):sums[a["lot_kind"]][a["class"]]+=D(a["vvv"])
    dxrows=[a for a in readcsv(s/'outflow-classes.csv') if a['hop']=='1' and a['class']=='dex']
    details=breakdown(readcsv(s/'fifo-lots.csv'),dxrows)
    sourcefiles['SUPPLY-3/outflow-classes.csv']=s/'outflow-classes.csv'
    people=readcsv(s/"recipient-summary.csv")
    den={k:str(sum(D(a["received_"+k+"_vvv"]) for a in people)) for k in ("direct","stream")}
    weeks=[{k:a[k] for k in ('week_start_utc','vesting_forward_vvv','emitted_vvv','burned_vvv_assumed','program_vvv')} for a in readcsv(cal/"calendar-weekly.csv") if '2026-12-21'<=a['week_start_utc']<='2027-03-08']
    assert len(weeks)==12 and len(people)==38
    # A finite, explicitly truncated USD spot ladder. No derivative order flow.
    def rows(name):
        with gzip.open(m/name,'rt') as f:
            for a in csv.DictReader(f):
                if a["ts_utc"]==STAMP and a["coin"]=="VVV" and a["venue"]=="coinbase":yield a
                if a["ts_utc"]>STAMP:break
    snap=next(rows('book-samples.csv.gz')); mid=D(snap['mid'])
    bids=sorted([(a['price'],a['size_base']) for a in rows('books.csv.gz') if a['side']=='bid' and D(a['price'])>=mid*D('.98')],key=lambda t:D(t[0]),reverse=True)
    assert bids and D(bids[0][0])==D(snap['best_bid'])
    # Raw packet retains top 25; full-book USD notionals survive in summary bands.
    assert len(bids)==25 and 0<sum(D(p)*D(q) for p,q in bids)<=D(snap['bid2_usd'])
    assert D(snap['bid05_usd'])<=D(snap['bid1_usd'])<=D(snap['bid2_usd'])
    b=rpc("eth_getBlockByNumber",[hex(BLOCK),False])
    assert b["hash"].lower()==BLOCK_HASH and int(b["timestamp"],16)==1797424910
    assert "0x"+call(POOL,"0x0dfe1681")[-40:]==WETH and "0x"+call(POOL,"0xd21220a7")[-40:]==TOKEN and int(call(POOL,"0x22be3de1"),16)==0
    reserves=call(POOL,"0x0902f1ac")[2:]; y=int(reserves[:64],16); x=int(reserves[64:128],16)
    factory="0x"+call(POOL,"0xc45a0155")[-40:]; fee=int(call(factory,"0xcc56b2c5"+POOL[2:].zfill(64)+"0"*64),16)
    checked={}
    for q in (1,1000,10000):
        wei=q*10**18
        actual=int(call(POOL,"0xf140a35a"+format(wei,"064x")+TOKEN[2:].zfill(64)),16)
        net=wei-wei*fee//10000
        assert actual==net*y//(x+net)
        checked[str(q)]=str(actual)
    receipts=[]
    for label,tx,who in EXAMPLES:
        r=rpc("eth_getTransactionReceipt",[tx]); assert r['status']=='0x1'; legs=[]
        for lg in r['logs']:
            t=lg['topics']
            if len(t)!=3 or t[0].lower()!=TRANSFER:continue
            src,dst="0x"+t[1][-40:].lower(),"0x"+t[2][-40:].lower()
            if who in (src,dst):legs.append(dict(token=lg['address'].lower(),sender=src,receiver=dst,base_units=str(int(lg['data'],16)),log_index=int(lg['logIndex'],16)))
        assert legs
        receipts.append(dict(kind=label,tx=tx,wallet=who,block=int(r['blockNumber'],16),block_hash=r['blockHash'],legs=legs))
    return dict(asset=TOKEN,chain="Base mainnet",cohort_end_block=71171549,recipients=len(people),streams=41,received=den,trade_evidence=details,disposed={k:{i:str(j) for i,j in v.items()} for k,v in sums.items()},weekly=weeks,source_sha256={k:filehash(v) for k,v in sourcefiles.items()},pool=dict(address=POOL,block=BLOCK,block_hash=b["hash"],vvv_wei=str(x),weth_wei=str(y),fee_bps=fee,checks_weth_wei=checked),cex=dict(venue="Coinbase VVV-USD spot",timestamp=STAMP,mid=str(mid),best_ask=snap["best_ask"],top_bids=bids,bid_quote_usd_by_bps={str(n):snap[k] for n,k in [(50,"bid05_usd"),(100,"bid1_usd"),(200,"bid2_usd")]},url=snap["url"]),receipts=receipts)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument('workers',type=Path);a=p.parse_args()
    print(json.dumps(collect(a.workers),sort_keys=True,separators=(',',':')))
