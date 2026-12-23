"""Replay the privately preregistered mixed-lot address-frame coverage; no RPC or quotes."""
import csv
import gzip
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

PIN = "8ee3e7d505f29abb9e4693c6fda1a11e5a7ee5e2"
INPUTS = {   # SHA-256 of the registered inputs; a changed file is refused
    "source/fifo-lots.csv.gz": "651ff4e5fa383eed5879aed914aa6e40c86b3135f95f2897a27dba7acc2273a0",
    "source/dex-counterlegs.csv.gz": "db7e637ce9b31b02457a5b5b65f6553c593bfb9742b0bfe5fe869d2882db0d31",
    "stream-window-selection.json": "0c763bb5192a2ee80b7bd569efe2f007e2941353a988701ba1e9076751039467",
    "stream-rank-two-selection.json": "16aabcfe2f28502243f840fab9815b22daf7e470b2deeed12226e042d304f990",
}
POOL = "0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce"
HERE = Path(__file__).resolve().parent
ZERO = Decimal(0)


def source(name):
    data = (HERE / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != INPUTS[name]:
        raise ValueError(f"{name} differs from the registered input")
    return data


def table(name):
    return csv.DictReader(io.StringIO(gzip.decompress(source("source/" + name + ".csv.gz")).decode()))


def addr(v):
    if not re.fullmatch(r"0x[0-9a-f]{40}", v.lower()):
        raise ValueError("malformed address")
    return v.lower()


def mixed_frame(lots, legs, locks):
    groups, labels = defaultdict(list), defaultdict(list)
    for r in lots:
        tx = r["tx"].lower()
        if not re.fullmatch(r"0x[0-9a-f]{64}", tx):
            raise ValueError("malformed FIFO hash")
        groups[tx].append(r)
    for r in legs:
        labels[(r["tx"].lower(), r["recipient"].lower(), r["destination"].lower())].append(r)
    known = set()
    for tx in locks:
        recipients = {addr(r["recipient"]) for r in groups.get(tx, [])}
        if len(recipients) != 1:
            raise ValueError("missing or ambiguous locked recipient")
        known.update(recipients)
    rejected, eligible, candidates = Counter(), [], 0
    for tx, rows in groups.items():
        def at_pool(r):
            return r["class"] == "dex" and r["destination"].lower() == POOL
        if not any(r["lot_kind"] == "stream" and at_pool(r) for r in rows):
            continue
        kinds = {r["lot_kind"] for r in rows}
        if kinds != {"stream", "other"}:
            continue
        candidates += 1
        recipients = {addr(r["recipient"]) for r in rows}
        times = {r["out_ts_utc"] for r in rows}
        if len(recipients) != 1 or len(times) != 1 or not all(at_pool(r) for r in rows):
            rejected["identity"] += 1
            continue
        who, utc = next(iter(recipients)), next(iter(times))
        # Fixed format makes chronological ordering reproducible without local timezone.
        datetime.strptime(utc, "%Y-%m-%dT%H:%M:%SZ")
        weights = [Decimal(r["vvv"]) for r in rows]
        if not all(w.is_finite() and w > 0 for w in weights):
            rejected["weight"] += 1
            continue
        gross = sum(weights, ZERO)
        partial = sum((w for w, r in zip(weights,rows) if r["lot_kind"] == "stream"), ZERO)
        if gross < 100:
            rejected["below_threshold"] += 1
            continue
        keyed = labels[(tx, who, POOL)]
        if len(keyed) != 1 or keyed[0]["note"].strip().lower() != "measured" or not keyed[0]["asset_back"].strip():
            rejected["counterleg"] += 1
            continue
        eligible.append(dict(utc=utc,tx=tx,recipient=who,gross_fifo_vvv=str(gross),stream_fifo_vvv=str(partial)))
    per = defaultdict(list)
    for e in sorted(eligible,key=lambda e:(e["utc"],e["tx"])):
        per[e["recipient"]].append(e)
    new = sorted(set(per) - known)
    assert candidates == len(eligible) + sum(rejected.values())
    return dict(pinned_input=PIN, before_filters_mixed_hashes=candidates, rejected=dict(sorted(rejected.items())),
                eligible_hashes=len(eligible), distinct_eligible_addresses=len(per),
                already_observed_eligible_addresses=len(set(per) & known), new_addresses=len(new),
                by_recipient=[dict(recipient=a,prior_window=a in known,eligible_hashes=len(per[a])) for a in sorted(per)],
                selected=[per[a][0] for a in new])


if __name__ == "__main__":
    locks = [json.loads(source(x))["tx"].lower() for x in ("stream-window-selection.json","stream-rank-two-selection.json")]
    print(json.dumps(mixed_frame(table("fifo-lots"),table("dex-counterlegs"),locks),indent=2))
