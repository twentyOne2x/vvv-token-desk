import copy
import json
import unittest
from unittest.mock import patch

import sale_window as sw


class WindowTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(sw.PATH.read_text())

    def test_exact_observed_fill_and_inferred_state(self):
        self.assertEqual(sw.analyze(self.data), (1430339174418256486418, 291688664180767316044304, 2440299115967923002))

    def test_distinct_prior_close_and_endpoint_order(self):
        y, x, fill = sw.analyze(self.data)
        a,b,c,d,e = self.data["states"]
        self.assertNotEqual((a["weth"],a["vvv"]),(y,x))
        self.assertEqual([s["quote_weth"]>fill for s in (b,c,d,e)],[False,True,False,False])
        self.assertEqual([s["weth"]>y for s in (b,c,d,e)],[False,True,False,False])

    def test_rejects_bad_anchor_fee_swapped_or_changed_event(self):
        for edit in (
            lambda z: z["states"][1].update(hash=z["states"][0]["hash"]),
            lambda z: z["states"][2].update(unix=z["states"][1]["unix"]),
            lambda z: z["states"][2].update(fee_bps=86),
            lambda z: z["events"][0][2].__setitem__(1,0),
            lambda z: z["events"].reverse(),
            lambda z: z["events"][2][2].__setitem__(0,1),
            lambda z: z["states"][0].update(quote_weth=1),
            lambda z: z["transfers"][-1].__setitem__(3, sw.POOL),
            lambda z: z["states"].pop(2),
        ):
            with self.subTest(edit=edit):
                z=copy.deepcopy(self.data); edit(z)
                with self.assertRaises(ValueError): sw.analyze(z)

    def test_no_fallback_to_unpinned_state(self):
        with patch.object(sw, "rpc", side_effect=ValueError("archive unavailable")) as p:
            with self.assertRaisesRegex(ValueError, "archive unavailable"): sw.collect_window()
            p.assert_called_once_with("eth_chainId", [])


if __name__ == "__main__":
    unittest.main()
