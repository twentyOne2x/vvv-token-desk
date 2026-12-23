import json
import subprocess
import sys
import unittest
from pathlib import Path

from replay import BINS, recipient_matrix

HERE = Path(__file__).resolve().parent


def person(name, stream="1", direct="0"):
    return {"recipient": name, "received_stream_vvv": stream, "received_direct_vvv": direct}


def lot(name, kind, route, tx="tx", destination="venue", amount="1"):
    return dict(recipient=name, lot_kind=kind, tx=tx, destination=destination, vvv=amount, **{"class": route})


def label(name, grade="measured", asset="USDC", tx="tx", destination="venue"):
    return dict(recipient=name, note=grade, asset_back=asset, tx=tx, destination=destination)


class PresenceTests(unittest.TestCase):
    def assert_partition(self, choices, expected):
        self.assertEqual(list(choices), list(BINS))
        self.assertEqual(list(choices.values()), expected)

    def test_duplicates_and_shared_people_are_not_routes_or_extra_addresses(self):
        people = [person("A", direct="2"), person("B"), person("C", stream="0", direct="2"), person("D")]
        lots = [lot("a", "stream", "dex")] * 2 + [
            lot("A", "direct", "cex"), lot("c", "direct", "cex"), lot("b", "stream", "dex")
        ]
        legs = [label("a"), label("A", grade=" MEASURED ", asset=" usdc ")]
        frame = recipient_matrix(people, lots, legs)
        self.assertEqual([frame[k]["positive_recipient_addresses"] for k in frame], [3, 2, 4])
        self.assert_partition(frame["stream"]["archive_dex_v_labeled"], [2, 0, 0, 1])
        self.assert_partition(frame["direct"]["archive_dex_v_labeled"], [0, 2, 0, 0])
        self.assert_partition(frame["stream+direct"]["archive_dex_v_labeled"], [1, 1, 1, 1])
        self.assert_partition(frame["stream+direct"]["measured_label_dex_v_labeled"], [0, 1, 1, 2])

    def test_missing_inferred_conflicting_blank_and_wrong_destination_are_not_measured(self):
        people = [person(a) for a in "abcdefg"]
        lots = [lot(a, "stream", "dex") for a in "abcdefg"]
        legs = [
            label("b", grade="inferred"),
            label("c", asset=""),
            label("d", destination="another venue"),
            label("e"),
            label("e", asset="DIEM"),
            label("f"),
            label("f", grade="", asset=""),
            label("g", asset="DIEM"),
        ]
        panel = recipient_matrix(people, lots, legs)["stream"]
        self.assert_partition(panel["archive_dex_v_labeled"], [7, 0, 0, 0])
        self.assert_partition(panel["measured_label_dex_v_labeled"], [1, 0, 0, 6])

    def test_inferred_forwarders_are_optional_and_both_bin_is_disjoint(self):
        people = [person(a) for a in "abcd"]
        lots = [
            lot("a","stream","dex"), lot("a","stream","cex_deposit"),
            lot("b","stream","cex_deposit"), lot("b","stream","cex"),
            lot("c","stream","cex_deposit"), lot("d","stream","passed"),
            lot("d","stream","cex", amount="0"),
            lot("d","other","cex", amount="4"),
        ]
        panel = recipient_matrix(people, lots, [label("a")])["stream"]
        self.assert_partition(panel["archive_dex_v_labeled"], [1, 1, 0, 2])
        self.assert_partition(panel["archive_dex_v_labeled_or_inferred"], [0, 2, 1, 1])
        self.assert_partition(panel["measured_label_dex_v_labeled_or_inferred"], [0, 2, 1, 1])

    def test_denominator_refuses_duplicate_or_unfunded_identities(self):
        with self.assertRaisesRegex(ValueError, "duplicate recipient"):
            recipient_matrix([person("A"),person("a")], [], [])
        with self.assertRaisesRegex(ValueError, "no matching funded recipient"):
            recipient_matrix([person("a", stream="0")], [lot("a", "stream", "dex")], [])
        with self.assertRaisesRegex(ValueError, "nonfinite"):
            recipient_matrix([person("a", stream="Infinity")], [], [])

    def test_documented_cli_reproduces_frame_byte_for_byte(self):
        got = subprocess.check_output([sys.executable, str(HERE / "replay.py"), str(HERE)])
        self.assertEqual(got, (HERE / "frame.json").read_bytes())
        for panel in json.loads(got).values():
            for kind, counts in panel.items():
                if kind != "positive_recipient_addresses":
                    self.assertEqual(sum(counts.values()), panel["positive_recipient_addresses"])


if __name__ == "__main__":
    unittest.main()
