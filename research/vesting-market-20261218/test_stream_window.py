import copy
import json
import unittest
from unittest.mock import patch

import stream_window as sw


class StreamWindowTest(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(sw.PATH.read_text())

    def test_selection_replays_to_frozen_case(self):
        counts,candidates=sw.select()
        self.assertEqual(list(counts.values()),[45,10,9,9])
        self.assertEqual(candidates[0]["tx"],sw.TX)
        self.assertEqual([x["asset"] for x in candidates[:3]],["DIEM","USDC","USDC"])

    def test_original_liquidity_and_later_contract_quotes(self):
        y,x,py,px,out,fee=sw.analyze(self.data)
        self.assertEqual((y,x,out,fee),(1286506036255228095480,1584616206536714941444156,80938577877317839,30))
        a,b,c,d,e=self.data["states"]
        self.assertEqual((y,x),(a["weth"],a["vvv"]))
        for s in (b,c,d):
            self.assertEqual((py,px),(s["weth"],s["vvv"]))
            self.assertEqual(s["quote_weth"],b["quote_weth"])
        self.assertLess(e["quote_weth"],b["quote_weth"])
        self.assertLess(b["quote_weth"],out)

    def test_rejects_mixed_lot_wrong_proceeds_and_extra_pool_swap(self):
        for edit in (
            lambda z: z["events"].append(z["events"][-1]),
            lambda z: z["events"][2][2].__setitem__(1,sw.SIZE-1),
            lambda z: z["transfers"][-2].__setitem__(1,sw.USDC),
            lambda z: z["transfers"][-2].__setitem__(3,sw.POOL),
            lambda z: z["states"][-1].update(hash=z["states"][0]["hash"]),
        ):
            with self.subTest(edit=edit):
                z=copy.deepcopy(self.data); edit(z)
                with self.assertRaises(ValueError): sw.analyze(z)
        counts,cc=sw.select()
        cc[0]["amount"]="99.9998"
        with patch.object(sw,"select",return_value=(counts,cc)):
            with self.assertRaisesRegex(ValueError,"lot/receipt"): sw.analyze(self.data)

    def test_read_only_default_and_no_latest_fallback(self):
        with patch("sale_window.rpc", side_effect=ValueError("no archive")) as p:
            sw.analyze(self.data)
            p.assert_not_called()
            with self.assertRaisesRegex(ValueError,"no archive"): sw.collect_window()
            p.assert_called_once_with("eth_chainId", [])


if __name__=="__main__":
    unittest.main()
