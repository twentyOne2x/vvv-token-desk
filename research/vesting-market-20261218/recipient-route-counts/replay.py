"""Replay recipient counts using only the registered input tables."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "source"
INPUTS = {   # SHA-256 of the registered inputs; a changed file is refused
    "recipient-summary": "b81f06dfafd55a9330c829c8558558b63f1d979c00720608c8d6e70e16ae704c",
    "fifo-lots": "651ff4e5fa383eed5879aed914aa6e40c86b3135f95f2897a27dba7acc2273a0",
    "dex-counterlegs": "db7e637ce9b31b02457a5b5b65f6553c593bfb9742b0bfe5fe869d2882db0d31",
}
KINDS = ("stream", "direct")
ROUTES = {"cex", "cex_deposit", "dex"}
BINS = ("dex_only", "exchange_transfer_only", "both", "neither")


def archived_table(name):
    payload = (SOURCE / f"{name}.csv.gz").read_bytes()
    if hashlib.sha256(payload).hexdigest() != INPUTS[name]:
        raise ValueError(f"{name} differs from the registered input")
    return list(csv.DictReader(io.StringIO(gzip.decompress(payload).decode("utf-8"))))


def evidence_key(row):
    return tuple(row[name].lower() for name in ("tx", "recipient", "destination"))


def route_bins(flags, dex_flag, exchange_flags):
    counts = Counter()
    for seen in flags.values():
        dex = dex_flag in seen
        exchange = bool(exchange_flags & seen)
        counts[
            "both" if dex and exchange else
            "dex_only" if dex else
            "exchange_transfer_only" if exchange else "neither"
        ] += 1
    return {name: counts[name] for name in BINS}


def positive(value):
    quantity = Decimal(value)
    if not quantity.is_finite():
        raise ValueError("archive contains a nonfinite quantity")
    return quantity > 0


def recipient_matrix(people, lots, counterlegs):
    # A presence test is per recipient/transaction/destination, not per lot
    # or as a sum of output amounts. Exact normalized label repeats collapse.
    evidence = defaultdict(set)
    for row in counterlegs:
        evidence[evidence_key(row)].add(
            (row["note"].strip().lower(), row["asset_back"].strip().upper())
        )
    seen_by_kind = {kind: {} for kind in KINDS}
    addresses = set()
    for row in people:
        address = row["recipient"].lower()
        if address in addresses:
            raise ValueError("duplicate recipient in denominator")
        addresses.add(address)
        for kind in KINDS:
            if positive(row[f"received_{kind}_vvv"]):
                seen_by_kind[kind][address] = set()

    for row in lots:
        kind, route = row["lot_kind"], row["class"]
        if kind not in KINDS or not positive(row["vvv"]):
            continue
        address = row["recipient"].lower()
        if address not in seen_by_kind[kind]:
            raise ValueError(f"{kind} lot has no matching funded recipient")
        if route not in ROUTES:
            continue
        flags = seen_by_kind[kind][address]
        flags.add(route)
        labels = evidence[evidence_key(row)]
        if route == "dex" and len(labels) == 1:
            grade, asset = next(iter(labels))
            if grade == "measured" and asset:
                flags.add("dex_measured_label")

    union = {
        address: seen_by_kind["stream"].get(address, set())
        | seen_by_kind["direct"].get(address, set())
        for address in seen_by_kind["stream"].keys() | seen_by_kind["direct"].keys()
    }

    def panel(flags):
        directed = {"cex"}
        with_forwarders = {"cex", "cex_deposit"}
        return {
            "positive_recipient_addresses": len(flags),
            "archive_dex_v_labeled": route_bins(flags, "dex", directed),
            "archive_dex_v_labeled_or_inferred": route_bins(flags, "dex", with_forwarders),
            "measured_label_dex_v_labeled": route_bins(flags, "dex_measured_label", directed),
            "measured_label_dex_v_labeled_or_inferred": route_bins(
                flags, "dex_measured_label", with_forwarders
            ),
        }

    return {
        "stream": panel(seen_by_kind["stream"]),
        "direct": panel(seen_by_kind["direct"]),
        "stream+direct": panel(union),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", help="Not needed. Accepted so older commands still run")
    parser.parse_args()
    people = archived_table("recipient-summary")
    if len(people) != 38:
        raise ValueError("unexpected denominator in pinned archive")
    frame = recipient_matrix(people, archived_table("fifo-lots"), archived_table("dex-counterlegs"))
    print(json.dumps(frame, indent=2))


if __name__ == "__main__":
    main()
