import json
import unittest
from mixed_address_frame import HERE, POOL, mixed_frame


class FrameTest(unittest.TestCase):
    def setUp(self):
        self.old = "0x" + "1" * 40
        self.new = "0x" + "2" * 40
        self.lock = "0x" + "0" * 64
        self.z = "0x" + "f" * 64
        self.a = "0x" + "a" * 64

    def row(self, tx, who, kind, value, instant="2025-01-27T19:57:29Z"):
        return dict(tx=tx, recipient=who, lot_kind=kind, vvv=value, destination=POOL, out_ts_utc=instant, **{"class": "dex"})

    def leg(self, tx, who, asset="example", note="measured"):
        return dict(tx=tx,recipient=who,destination=POOL,asset_back=asset,note=note)

    def test_hash_tiebreak_and_gross_not_pure(self):
        row = self.row
        rows=[row(self.lock,self.old,"stream","100")]
        for tx in (self.z,self.a):
            rows.extend([row(tx,self.new,"other","99"),row(tx,self.new,"stream","1")])
        r=mixed_frame(rows,[self.leg(self.z,self.new),self.leg(self.a,self.new)],[self.lock])
        self.assertEqual((r["eligible_hashes"],r["new_addresses"]), (2,1))
        case,=r["selected"]
        self.assertEqual((case["tx"],case["gross_fifo_vvv"],case["stream_fifo_vvv"]),(self.a,"100","1"))

    def test_non_measured_or_duplicate_label_not_admitted(self):
        row=self.row
        rows=[row(self.lock,self.old,"stream","100"),row(self.z,self.new,"stream","5"),row(self.z,self.new,"other","102")]
        for labels in ([], [self.leg(self.z,self.new,note="inferred")], [self.leg(self.z,self.new,asset="")], [self.leg(self.z,self.new)]*2):
            with self.subTest(labels=labels):
                self.assertEqual(mixed_frame(rows,labels,[self.lock])["rejected"],{"counterleg":1})

    def test_zero_is_valid_when_only_old_addresses(self):
        row=self.row
        rows=[row(self.lock,self.old,"stream","100"),row(self.z,self.old,"stream","5"),row(self.z,self.old,"other","102")]
        r=mixed_frame(rows,[self.leg(self.z,self.old)],[self.lock])
        self.assertEqual((r["already_observed_eligible_addresses"], r["selected"]),(1,[]))

    def test_archive_byte_replay(self):
        import subprocess
        import sys
        got=subprocess.check_output([sys.executable,str(HERE/"mixed_address_frame.py")])
        self.assertEqual(got,(HERE/"mixed-address-selection.json").read_bytes())
        self.assertEqual(json.loads(got)["new_addresses"],0)


if __name__ == "__main__":
    unittest.main()
