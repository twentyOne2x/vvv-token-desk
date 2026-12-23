import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from replay import HERE, compare, outward, read_pin, replay


class ResetScenarios(unittest.TestCase):
    def test_outward_rounding_never_overstates_lower_bound_or_hides_upper(self):
        D = Decimal
        self.assertEqual(outward(D("0"), D("0")), [0, 0])
        self.assertEqual(outward(D("1.99"), D("2.01")), [1, 3])
        self.assertEqual(outward(D("9.00"), D("10.00")), [9, 10])

    def test_off_diagonals_only_move_their_own_venue(self):
        for rows in replay(HERE.parent).values():
            a, b, c, d = rows
            self.assertEqual(len({(r["cex_vvv_units"], r["dex_vvv_units"]) for r in rows}), 1)
            self.assertEqual(a["dex_shortfall_pct"], c["dex_shortfall_pct"])
            self.assertEqual(b["dex_shortfall_pct"], d["dex_shortfall_pct"])
            self.assertNotEqual(a["dex_shortfall_pct"], b["dex_shortfall_pct"])
            key = "cex_outside_2pct_outward_display_vvv"
            self.assertEqual(a[key], b[key])
            self.assertEqual(c[key], d[key])
            self.assertNotEqual(a[key], c[key])

    def test_diagonals_match_published_80_20_controls(self):
        scenarios = replay(HERE.parent)
        # Exact displayed values from the original merged liquidity-renewal.md.
        expected = {
            "1": [(1, "2.8892", [0, 0]), (7, "13.5106", [62271, 62515])],
            "12": [(1, "2.7116", [0, 0]), (84, "45.7295", [409008, 409252])],
        }
        for horizon, rows in scenarios.items():
            got = [
                (r["cex_cadence_days"], format(Decimal(r["dex_shortfall_pct"]), ".4f"),
                 r["cex_outside_2pct_outward_display_vvv"])
                for r in rows if r["cex_cadence_days"] == r["dex_cadence_days"]
            ]
            self.assertEqual(got, expected[horizon])

    def test_refuses_unavailable_schedule_or_inconsistent_quantity(self):
        with self.assertRaisesRegex(ValueError, "all scheduled weeks"):
            compare(None, {"weekly": []}, 1)
        def mismatched(_s, _w, _share, interval):
            return {"cex_units": interval, "dex_units": 3}
        with self.assertRaisesRegex(ValueError, "changed offered units"):
            compare(mismatched, {"weekly": [{}]}, 1)

    def test_pins_both_data_and_model(self):
        with tempfile.TemporaryDirectory() as td:
            for name in ("snapshot.json", "refill.py"):
                (Path(td) / name).write_bytes((HERE.parent / name).read_bytes() + b"\n")
                with self.assertRaisesRegex(ValueError, "does not match frozen"):
                    read_pin(Path(td), name)

    def test_cli_byte_replay(self):
        output = subprocess.check_output([sys.executable, str(HERE / "replay.py")])
        self.assertEqual(output, (HERE / "frame.json").read_bytes())
        self.assertEqual(list(json.loads(output)), ["1", "12"])


if __name__ == "__main__":
    unittest.main()
