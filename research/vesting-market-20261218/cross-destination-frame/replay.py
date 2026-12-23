"""Cross-destination archive feasibility. Usage: python3 cross-destination-frame/replay.py . from research/vesting-market-20261218."""
import sys, hashlib, csv, gzip, io, json
from collections import defaultdict, Counter
from decimal import Decimal
from pathlib import Path
pin='8ee3e7d505f29abb9e4693c6fda1a11e5a7ee5e2'   # development commit where the inputs were registered
INPUTS = {   # SHA-256 of the registered inputs; a changed file is refused
    "source/fifo-lots.csv.gz": "651ff4e5fa383eed5879aed914aa6e40c86b3135f95f2897a27dba7acc2273a0",
    "source/dex-counterlegs.csv.gz": "db7e637ce9b31b02457a5b5b65f6553c593bfb9742b0bfe5fe869d2882db0d31",
    "stream-window-selection.json": "0c763bb5192a2ee80b7bd569efe2f007e2941353a988701ba1e9076751039467",
    "stream-rank-two-selection.json": "16aabcfe2f28502243f840fab9815b22daf7e470b2deeed12226e042d304f990",
}
pool='0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce'
def obj(name):
    data=(Path(sys.argv[1])/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=INPUTS[name]:raise ValueError(name+' differs from the registered input')
    return data
def table(name): return csv.DictReader(io.StringIO(gzip.decompress(obj('source/'+name+'.csv.gz')).decode()))
groups=defaultdict(list); labels=defaultdict(list)
for r in table('fifo-lots'):groups[r['tx'].lower()].append(r)
for r in table('dex-counterlegs'): labels[r['tx'].lower(),r['recipient'].lower(),r['destination'].lower()].append(r)
locks={json.loads(obj(f))['tx'].lower() for f in ('stream-window-selection.json','stream-rank-two-selection.json')}
known={r['recipient'].lower() for h in locks for r in groups[h]}
assert len(known)==2
admitted=[]; stages=Counter()
for tx, rows in groups.items():
    if not any(r['lot_kind']=='stream' and r['class']=='dex' for r in rows):continue
    stages['all_stream_dex_hashes']+=1
    if not all(r['lot_kind']=='stream' and r['class']=='dex' for r in rows):continue
    K={(r['recipient'].lower(),r['destination'].lower(),r['out_ts_utc']) for r in rows}
    if len(K)!=1:continue
    who,dst,utc=next(iter(K));weights=[Decimal(r['vvv']) for r in rows]
    if not all(w.is_finite() and w>0 for w in weights):continue
    stages['pure_single_positive_hashes']+=1
    if sum(weights)<100:continue
    stages['min_100_hashes']+=1
    rr=labels[tx,who,dst]
    if len(rr)!=1 or rr[0]['note'].strip().lower()!='measured' or not rr[0]['asset_back'].strip():continue
    stages['measured_hashes']+=1
    admitted.append((tx,who,dst))
def summary(arr):
    return {'distinct_hashes':len(arr),'distinct_destinations':len({e[2] for e in arr}),
            'distinct_recipients':len({e[1] for e in arr}),'not_among_two_previous_recipients':len({e[1] for e in arr}-known)}
assert len({x[0] for x in admitted})==len(admitted)
assert summary([a for a in admitted if a[2]==pool])['distinct_hashes']==9
print(json.dumps({'pinned_source':pin,'counts':stages,'all_destinations':summary(admitted),
'original_destination':summary([a for a in admitted if a[2]==pool]),'all_other_destinations':summary([a for a in admitted if a[2]!=pool])},indent=2,sort_keys=True))
