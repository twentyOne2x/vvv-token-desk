"""Offline concentration replay."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import defaultdict
from decimal import Decimal, localcontext
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "source/fifo-lots.csv.gz"
SHA256 = "651ff4e5fa383eed5879aed914aa6e40c86b3135f95f2897a27dba7acc2273a0"   # the registered input; a changed file is refused
ROUTES = {"dex": {"dex"}, "labeled_cex": {"cex"}, "broad_cex": {"cex", "cex_deposit"}}
Z = Decimal(0)
ROUND = Decimal("0.001")


def pct(top, denominator):
    return str((100 * top / denominator).quantize(ROUND)) if denominator else None


def concentration(rows):
    result = {}
    with localcontext() as ctx:
        # Keep the archive's finite decimal precision until final percentage display.
        ctx.prec = 48
        for panel, kinds in (("streams", {"stream"}), ("upfront", {"direct"}), ("combined", {"stream","direct"})):
            volumes = {route: defaultdict(Decimal) for route in ROUTES}
            for row in rows:
                if row["lot_kind"] not in kinds or row["class"] not in {"dex","cex","cex_deposit"}:
                    continue
                q = Decimal(row["vvv"])
                if not q.is_finite():
                    raise ValueError("nonfinite quantity")
                if q <= 0:
                    continue
                for route, classes in ROUTES.items():
                    if row["class"] in classes:
                        volumes[route][row["recipient"].lower()] += q
            observed = set(volumes["dex"]) | set(volumes["broad_cex"])
            common = min(observed, key=lambda a: (
                -volumes["dex"].get(a, Z) - volumes["broad_cex"].get(a, Z), a
            )) if observed else None
            result[panel] = {}
            for route, accounts in volumes.items():
                largest = sorted(accounts.values(), reverse=True)
                total = sum(largest, Z)
                leader = max(largest, default=Z)
                result[panel][route] = {
                    "positive_addresses": len(largest),
                    "total_vvv": str(total),
                    "top_one_pct": pct(leader, total),
                    "top_three_pct": pct(sum(largest[:3], Z), total),
                    "without_largest_in_this_route_vvv": str(total - leader),
                    "without_common_dex_plus_broad_cex_largest_vvv": str(total - accounts.get(common, Z)),
                }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", help="Not needed. Accepted so older commands still run")
    parser.parse_args()
    blob = SOURCE.read_bytes()
    if hashlib.sha256(blob).hexdigest() != SHA256:
        raise ValueError(f"{SOURCE.name} differs from the registered input")
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(blob).decode())))
    print(json.dumps(concentration(rows), indent=2))


if __name__ == "__main__":
    main()
