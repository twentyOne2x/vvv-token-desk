"""Offline conservation, price-impact and printed result invariants."""
import io
import json
import unittest
from contextlib import redirect_stdout
from decimal import Decimal as D
from refill import HERE, UNIT, capacity, display, run, schedule, split_units, swap

S = json.loads((HERE / "snapshot.json").read_text())
W = S["weekly"]
P = S["pool"]
X, Y = int(P["vvv_wei"]), int(P["weth_wei"])


class TestRenewal(unittest.TestCase):
    def test_exact_conservation_every_share(self):
        for share in (0, 1, 5000, 8000, 9999, 10000):
            for week in W:
                d = schedule([week], share)
                total = int((D(week['vesting_forward_vvv'])+D(week['program_vvv']))*UNIT)
                self.assertEqual(len(d), 7)
                self.assertEqual(sum(sum(pair) for pair in d), total)
                self.assertEqual(sum(c for c, _ in d), total*share//10000)
        self.assertEqual(split_units(8, 3), [3,3,2])

    def test_independent_chain_quotes(self):
        for amount, expected in P["checks_weth_wei"].items():
            self.assertEqual(swap(X,Y,P["fee_bps"],int(amount)*UNIT)[2], int(expected))

    def test_fee_is_not_retained_as_liquidity(self):
        a,b,v = swap(100000,100000,100,10000)
        self.assertEqual(a,109900)
        self.assertEqual(v,9900*100000//109900)
        self.assertGreaterEqual(a*b,100000**2)

    def test_no_refill_almost_matches_single_trade_to_roundoff(self):
        rows = schedule(W[:1], 8000)
        q = sum(d for c,d in rows)
        single = swap(X,Y,P["fee_bps"],q)[2]
        separate = run(S,W[:1],8000,7)['weth_units']
        self.assertLessEqual(abs(single-separate),len(rows)*2)

    def test_daily_refill_is_independent_fills(self):
        q = sum(swap(X,Y,P["fee_bps"],d)[2] for c,d in schedule(W[:1],8000))
        self.assertEqual(q,run(S,W[:1],8000,1)["weth_units"])

    def test_outside_band_conservation_and_partition(self):
        lo,hi = capacity(S['cex'])
        c = D(run(S,W[:1],8000,7)['cex_units'])/UNIT
        self.assertEqual(run(S,W[:1],8000,1)['outside_hi'],0)
        r = run(S,W[:1],8000,7)
        self.assertLess(abs(r['outside_lo']-(c-hi)), D('1e-20'))
        self.assertLess(abs(r['outside_hi']-(c-lo)), D('1e-20'))
        self.assertLess(r['outside_lo'],r['outside_hi'])

    def test_renewal_order_and_overflow_across_week_boundaries(self):
        one,two,seven,never = [run(S,W,8000,n) for n in (1,2,7,84)]
        self.assertLess(one['shortfall_pct'],two['shortfall_pct'])
        self.assertLess(two['shortfall_pct'],seven['shortfall_pct'])
        self.assertLess(seven['shortfall_pct'],never['shortfall_pct'])
        self.assertGreater(never['outside_lo'],seven['outside_hi'])
        self.assertEqual(len(schedule(W,8000)),84)
        self.assertEqual(never['dex_units'],one['dex_units'])

    def test_endpoints_and_bad_interval(self):
        self.assertIsNone(run(S,W,10000,7)['shortfall_pct'])
        self.assertEqual(run(S,W,0,7)['outside_hi'],0)
        for share in (-1,10001):
            with self.assertRaises(ValueError): schedule(W,share)
        with self.assertRaises(ValueError): run(S,W,8000,0)

    def test_mints_and_burns_do_not_change_unlock_offer(self):
        changed = [dict(w,emitted_vvv="999999",burned_vvv_assumed="0") for w in W]
        self.assertEqual(run(S,changed,8000,7),run(S,W,8000,7))

    def test_saved_report(self):
        out = io.StringIO()
        with redirect_stdout(out): display(S)
        self.assertEqual(out.getvalue(),(HERE/'liquidity-renewal.md').read_text())


if __name__ == "__main__": unittest.main()
