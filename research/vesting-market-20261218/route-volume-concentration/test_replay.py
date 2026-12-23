import subprocess
import sys
import unittest
from pathlib import Path

from replay import concentration

HERE = Path(__file__).resolve().parent


def lot(name, route, amount, kind="stream"):
    return {"recipient": name, "class": route, "vvv": amount, "lot_kind": kind}


class CoverageTests(unittest.TestCase):
    def test_same_address_dedupe_and_panel_union(self):
        observations = [lot("A","dex","1.5"), lot("a","dex","0.5","direct"), lot("b","dex","2.0")]
        frame = concentration(observations)
        self.assertEqual(frame["combined"]["dex"]["positive_addresses"], 2)
        self.assertEqual(frame["combined"]["dex"]["total_vvv"], "4.0")
        self.assertEqual(frame["combined"]["dex"]["top_one_pct"], "50.000")
        self.assertEqual(frame["streams"]["dex"]["total_vvv"], "3.5")
        self.assertEqual(frame["upfront"]["dex"]["total_vvv"], "0.5")

    def test_common_exclusion_not_two_separate_leaders(self):
        observations = [lot("a","dex","9"), lot("b","cex","8"), lot("c","cex_deposit","1"),lot("c","dex","2")]
        routes = concentration(observations)["streams"]
        dex, broad, named = routes["dex"], routes["broad_cex"], routes["labeled_cex"]
        self.assertEqual([dex["total_vvv"], broad["total_vvv"], named["total_vvv"]], ["11","9","8"])
        self.assertEqual([dex["without_common_dex_plus_broad_cex_largest_vvv"], broad["without_common_dex_plus_broad_cex_largest_vvv"]], ["2","9"])
        self.assertEqual(broad["without_largest_in_this_route_vvv"], "1")

    def test_ties_use_lowercase_address_and_never_report_identifiers(self):
        routes = concentration([lot("privateB","dex","4"), lot("privateA","cex","4")])["streams"]
        self.assertEqual(routes["labeled_cex"]["without_common_dex_plus_broad_cex_largest_vvv"], "0")
        self.assertNotIn("private", str(routes))

    def test_zero_disposition_is_not_an_address_or_a_percentage(self):
        routes = concentration([lot("a","dex","0"),lot("b","cex_deposit","9","other"),lot("c","liquidity","10")])["combined"]
        self.assertEqual(routes["dex"]["positive_addresses"], 0)
        self.assertEqual(routes["dex"]["total_vvv"], "0")
        self.assertIsNone(routes["dex"]["top_one_pct"])
        self.assertIsNone(routes["broad_cex"]["top_three_pct"])
        with self.assertRaisesRegex(ValueError,"nonfinite"):
            concentration([lot("a","dex","NaN")])

    def test_documented_cli_reproduces_frame(self):
        output = subprocess.check_output([sys.executable,str(HERE/"replay.py"),str(HERE)])
        self.assertEqual(output,(HERE/"frame.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
