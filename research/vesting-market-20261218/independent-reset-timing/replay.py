"""An archived, mechanical venue reset sensitivity; no live data or trade."""
import argparse
import hashlib
import itertools
import json
from decimal import Decimal
from pathlib import Path
from types import ModuleType

HERE = Path(__file__).resolve().parent
BASELINE = "bf56786c0c2678242facf75afa28dacadd2b207b"
PINNED = {
    "refill.py": "82be96dc3975810fc3c20f9c0b7dede6a0967622028f10b93bee4ba9761d274a",
    "snapshot.json": "5fb258c1f701060361238b9a344929c2d796ec67dedd103b9646ac487ff42bab",
}
SHARE = 8000


def read_pin(path, name):
    payload = (path / name).read_bytes()
    if hashlib.sha256(payload).hexdigest() != PINNED[name]:
        raise ValueError(f"{name} does not match frozen PR #2 baseline {BASELINE}")
    return payload


def load_baseline(study):
    model_path = study / "refill.py"
    source = read_pin(study, "refill.py")
    snapshot = json.loads(read_pin(study, "snapshot.json"))
    model = ModuleType("pinned_refill")
    model.__file__ = str(model_path)
    exec(compile(source, str(model_path), "exec"), model.__dict__)
    return model, snapshot


def outward(lo, hi):
    return [
        int(lo.to_integral_value(rounding="ROUND_FLOOR")),
        int(hi.to_integral_value(rounding="ROUND_CEILING")),
    ]


def compare(run, snapshot, weeks):
    """Reuse only each venue's own metric; no cross-venue coupling assumed."""
    window = snapshot["weekly"][:weeks]
    if len(window) != weeks:
        raise ValueError("all scheduled weeks must be present")
    horizon = weeks * 7
    base = {n: run(snapshot, window, SHARE, n) for n in (1, horizon)}
    if len({(x["cex_units"], x["dex_units"]) for x in base.values()}) != 1:
        raise ValueError("schedule changed offered units across reset scenarios")
    rows = []
    for c, d in itertools.product(base, repeat=2):
        cex, dex = base[c], base[d]
        lo, hi = cex["outside_lo"], cex["outside_hi"]
        rows.append({
            "cex_cadence_days": c,
            "dex_cadence_days": d,
            "cex_vvv_units": cex["cex_units"],
            "dex_vvv_units": dex["dex_units"],
            "dex_shortfall_pct": str(dex["shortfall_pct"]),
            "cex_outside_2pct_low_vvv": str(lo),
            "cex_outside_2pct_high_vvv": str(hi),
            "cex_outside_2pct_outward_display_vvv": outward(lo, hi),
        })
    return rows


def replay(study):
    model, snapshot = load_baseline(study)
    return {str(weeks): compare(model.run, snapshot, weeks) for weeks in (1, 12)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=HERE.parent, help="directory with the pinned study inputs")
    path = parser.parse_args().study
    print(json.dumps(replay(path), indent=2))


if __name__ == "__main__":
    main()
