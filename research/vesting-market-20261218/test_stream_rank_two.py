import copy
import json
import unittest
from unittest.mock import patch

import stream_rank_two as sw


class RankTwoTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(sw.PATH.read_text())

    def test_receipt_and_distinct_block_close(self):
        pre, post, out = sw.analyze(self.data)
        a,b,c,d,e = self.data["states"]
        self.assertEqual(pre, (a["weth"], a["vvv"]))
        self.assertNotEqual(post, (b["weth"], b["vvv"]))
        self.assertEqual(out, a["quote_weth"])
        self.assertEqual(sw.quote(sw.SIZE, *post, 30), 990329043694670275)
        self.assertEqual([x["quote_weth"] for x in (b,c,d,e)],
                         [990335782759016104,990335782759016104,990773806321521338,980355732242794801])

    def test_rejects_bad_fee_sender_terminal_and_split(self):
        for edit in (
            lambda z: z["events"][0][2].__setitem__(1,z["events"][0][2][1]+1),
            lambda z: z["events"].append(z["events"][-1]),
            lambda z: z["transfers"][0].__setitem__(2,sw.POOL),
            lambda z: z["transfers"][3].__setitem__(3,sw.POOL),
            lambda z: z["transfers"][3].__setitem__(4,4133215394),
            lambda z: z["transfers"][4].__setitem__(4,1),
            lambda z: z["states"][-1].update(hash=z["states"][0]["hash"]),
            lambda z: z["states"][3].update(quote_weth=z["states"][3]["quote_weth"]+1),
        ):
            with self.subTest(edit=edit):
                z=copy.deepcopy(self.data); edit(z)
                with self.assertRaises(ValueError): sw.analyze(z)

    def test_rank_and_archive_identity_are_sticky(self):
        counts,candidates=sw.select()
        with patch.object(sw,"select",return_value=(counts,[candidates[1],candidates[0],*candidates[2:]])):
            with self.assertRaisesRegex(ValueError,"rank"): sw.analyze(self.data)
        candidates[1]["amount"]="2172"
        with patch.object(sw,"select",return_value=(counts,candidates)):
            with self.assertRaisesRegex(ValueError,"archive"): sw.analyze(self.data)

    def test_report_contains_exact_offline_table(self):
        with patch("sale_window.rpc",side_effect=RuntimeError("no archive")) as p:
            table=sw.render_table(self.data)
            self.assertIn(table, (sw.ROOT/"stream-rank-two.md").read_text())
            p.assert_not_called()
            with self.assertRaisesRegex(RuntimeError,"no archive"): sw.collect_window()
            p.assert_called_once_with("eth_chainId", [])

if __name__ == "__main__":
    unittest.main()
