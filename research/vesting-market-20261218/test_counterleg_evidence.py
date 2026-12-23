import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from collect import ETH_INFERENCE, RECORDED, INFERRED, ROUTER, SWAP_INFERENCE, UNRESOLVED, breakdown

HERE = Path(__file__).resolve().parent


def leg(asset="USDC", note="measured", to="dst", who="wallet"):
    return {"recipient": who, "tx": "id", "destination": to, "asset_back": asset, "note": note}


def lot(vvv="2", kind="stream", to="dst", who="wallet", cls="dex"):
    return {"recipient": who, "tx": "id", "destination": to, "vvv": vvv, "lot_kind": kind, "class": cls}


class CounterlegEvidenceTests(unittest.TestCase):
    def assert_grade(self, evidence, grade, asset):
        self.assertEqual(
            breakdown([lot()], evidence),
            {"by_asset": {"stream": {asset: "2"}}, "by_grade": {"stream": {grade: "2"}}},
        )

    def test_only_documented_notes_support_archive_evidence(self):
        for note in ("measured", f"{ROUTER}; measured"):
            with self.subTest(note=note):
                self.assert_grade([leg(note=note)], RECORDED, "USDC")
        self.assert_grade([leg(note=f"{SWAP_INFERENCE}; measured")], INFERRED, "USDC")

    def test_eth_only_notes_reject_contradictory_asset(self):
        for note in (ETH_INFERENCE, f"{ROUTER}; {ETH_INFERENCE}", f"{SWAP_INFERENCE}; {ETH_INFERENCE}"):
            with self.subTest(note=note):
                self.assert_grade([leg(asset="ETH", note=note)], INFERRED, "ETH")
                self.assert_grade([leg(asset="USDC", note=note)], UNRESOLVED, "UNSPECIFIED")

    def test_truncated_csv_cells_are_unresolved(self):
        for item in (leg(note=None), leg(asset=None), leg(note=None, asset=None)):
            with self.subTest(item=item):
                self.assert_grade([item], UNRESOLVED, "UNSPECIFIED")

    def test_unsupported_including_measured_like_and_blank_notes_fail_closed(self):
        for item in (leg(note=""), leg(note="asset name copied; measured"), leg(note="inferred note from nowhere"),
                     leg(asset=""), leg(asset="UNSPECIFIED"), leg(to="other"), leg(who="other")):
            with self.subTest(item=item):
                self.assert_grade([item], UNRESOLVED, "UNSPECIFIED")
        self.assert_grade([], UNRESOLVED, "UNSPECIFIED")

    def test_distinct_labels_or_distinct_grades_are_ambiguous(self):
        for item in (leg(asset="DIEM"), leg(note=f"{ROUTER}; measured"), leg(note="")):
            with self.subTest(item=item):
                self.assert_grade([leg(), item], UNRESOLVED, "UNSPECIFIED")

    def test_one_annotation_does_not_duplicate_or_collapse_fifo_rows(self):
        evidence = [
            leg(), leg(asset=" usdc ", note=" MEASURED ", to=" DST ", who=" WALLET "),
            leg(asset="DIEM", to="separate"),
        ]
        rows = [lot(vvv="2"), lot(vvv="2"), lot(vvv="3", kind="direct"), lot(vvv="4", to="separate"),
                lot(vvv="5", kind="other"), lot(vvv="10", cls="cex_deposit")]
        totals = breakdown(rows, evidence)
        self.assertEqual(totals["by_asset"], {"stream": {"USDC": "4", "DIEM": "4"}, "direct": {"USDC": "3"}})
        self.assertEqual(totals["by_grade"], {"stream": {RECORDED: "8"}, "direct": {RECORDED: "3"}})

    def test_normalize_for_matching_but_preserve_published_cb_btc_key(self):
        self.assert_grade([leg(asset="cbBTC"), leg(asset=" CBBTC ")], RECORDED, "cbBTC")

    def test_degenerate_dex_inputs_refused(self):
        for size in ("0", "-1", "Infinity", "NaN"):
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, "positive finite"):
                breakdown([lot(vvv=size)], [leg()])

    def test_full_archive_cli_and_default_report(self):
        with patch("collect.rpc", side_effect=AssertionError("no live queries")):
            from verify import main
            main()
        text = subprocess.check_output([sys.executable, str(HERE / "replay.py")])
        self.assertEqual(text, (HERE / "default-replay.md").read_bytes())
        self.assertIn(b"table counts VVV input, not amounts received", text)
        self.assertIn(b"USDC-labeled input", text)
        self.assertNotIn(b"| recorded proceeds |", text)


if __name__ == "__main__":
    unittest.main()
