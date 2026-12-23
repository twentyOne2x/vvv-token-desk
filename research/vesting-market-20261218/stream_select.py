"""Replay the privately preregistered archive-only stream selection in chronological order."""
import csv
import gzip
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from collect import POOL

ROOT = Path(__file__).resolve().parent


def rows(name):
    with gzip.open(ROOT / "source" / (name+".csv.gz"), "rt") as f:
        return list(csv.DictReader(f))


def select():
    all_by_tx, counters = defaultdict(list), defaultdict(list)
    for r in rows("fifo-lots"):
        all_by_tx[r["tx"].lower()].append(r)
    for r in rows("dex-counterlegs"):
        counters[(r["tx"].lower(),r["recipient"].lower(),r["destination"].lower())].append(r)
    candidates, pool_stream, pure, sized = [], 0, 0, 0
    for tx,a in all_by_tx.items():
        if not any(r["lot_kind"]=="stream" and r["class"]=="dex" and r["destination"].lower()==POOL for r in a):
            continue
        pool_stream += 1
        who,_,stamp = a[0]["recipient"].lower(),a[0]["destination"],a[0]["out_ts_utc"]
        if not all(r["recipient"].lower()==who and r["destination"].lower()==POOL and r["out_ts_utc"]==stamp
                   and r["lot_kind"]=="stream" and r["class"]=="dex" and Decimal(r["vvv"])>0 for r in a):
            continue
        pure += 1
        gross=sum((Decimal(r["vvv"]) for r in a),Decimal(0))
        if gross < Decimal(100):continue
        sized += 1
        ret=counters[(tx,who,POOL)]
        if len(ret)!=1 or ret[0]["note"].strip().lower()!="measured" or not ret[0]["asset_back"].strip():continue
        candidates.append(dict(tx=tx,recipient=who,utc=stamp,amount=str(gross),asset=ret[0]["asset_back"]))
    candidates.sort(key=lambda c:(c["utc"],c["tx"]))
    return dict(pool_stream_hashes=pool_stream,pure_hashes=pure,at_least_100=sized,measured=len(candidates)),candidates


if __name__=="__main__":
    counts,candidates=select()
    print(counts)
    for i,c in enumerate(candidates[:3],1):
        print(i, c["utc"], c["tx"], c["amount"], c["asset"])
