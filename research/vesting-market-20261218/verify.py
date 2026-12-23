"""Verify the frozen simulation inputs against the original three worker CSVs."""
import csv, gzip, hashlib, io, json
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
from replay import validate
from collect import breakdown
HERE=Path(__file__).resolve().parent

def verify(data, rows):
    lots=defaultdict(lambda:defaultdict(D))
    for a in rows["SUPPLY-3/fifo-lots.csv"]:
        k=a["lot_kind"]
        if k in ("stream","direct"): lots[k][a["class"]]+=D(a["vvv"])
    expected={k:{c:D(x) for c,x in v.items()} for k,v in data["disposed"].items()}
    assert dict(lots)==expected, "lot classifications diverged"
    people=rows["SUPPLY-3/recipient-summary.csv"]
    assert len(people)==len({r["recipient"] for r in people})==data["recipients"]
    for k in ("direct","stream"):
        assert sum(D(a["received_"+k+"_vvv"]) for a in people)==D(data["received"][k])
    weeks=[a for a in rows["SUPPLY-8/calendar-weekly.csv"] if "2026-12-21"<=a["week_start_utc"]<="2027-03-08"]
    assert len(weeks)==len(data["weekly"])==12
    for a,b in zip(weeks,data["weekly"]): assert all(a[k]==v for k,v in b.items())
    assert breakdown(rows['SUPPLY-3/fifo-lots.csv'],rows['counterlegs'])==data['trade_evidence']
    validate(data)

def main():
    data=json.loads((HERE/"snapshot.json").read_text())
    rows={}
    for name in ("SUPPLY-3/fifo-lots.csv","SUPPLY-3/recipient-summary.csv","SUPPLY-8/calendar-weekly.csv"):
        uncompressed=gzip.decompress((HERE/"source"/(name.split("/")[1]+".gz")).read_bytes())
        assert hashlib.sha256(uncompressed).hexdigest()==data["source_sha256"][name], name
        rows[name]=list(csv.DictReader(io.StringIO(uncompressed.decode("utf-8"))))
    sliced=gzip.decompress((HERE/'source'/'dex-counterlegs.csv.gz').read_bytes())
    assert hashlib.sha256(sliced).hexdigest()=='36539c31ebf510252afc921c43174e2cbca8f6499c79404520bfd8513c327e2f'
    rows['counterlegs']=list(csv.DictReader(io.StringIO(sliced.decode('utf-8'))))
    verify(data,rows)
    print("Verified 3 original source hashes and counterleg-slice hash, evidence tiers, two cohort denominators, all FIFO disposition totals, 12 weekly source rows, 3 saved pool quote probes, 3 saved receipt shapes, and CEX/DEX boundary checks.")
if __name__=="__main__":main()
