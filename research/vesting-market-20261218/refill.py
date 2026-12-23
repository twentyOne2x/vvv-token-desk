"""Offline liquidity-renewal sensitivity; not an order or live market model."""
import json
from decimal import Decimal as D, localcontext
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNIT = 10**18


def split_units(quantity, n):
    """Conserve token base units; distribute indivisible remainders first."""
    each, remainder = divmod(quantity, n)
    return [each + int(i < remainder) for i in range(n)]


def schedule(weeks, cex_bps):
    if not isinstance(cex_bps, int) or not 0 <= cex_bps <= 10000:
        raise ValueError("CEX share must be 0..10000 basis points")
    days = []
    for week in weeks:
        qty = (D(week["vesting_forward_vvv"]) + D(week["program_vvv"])) * UNIT
        if qty < 0 or qty != qty.to_integral_value():
            raise ValueError("invalid unlock in token base units")
        qty = int(qty)
        cex = qty * cex_bps // 10000
        days.extend(zip(split_units(cex, 7), split_units(qty-cex, 7)))
    return days


def swap(x, y, fee_bps, gross):
    """Volatile pool: fee sent to PoolFees, reserves receive net input."""
    if min(x, y) <= 0 or not 0 <= fee_bps < 10000 or gross < 0:
        raise ValueError("invalid reserves, fee, or amount")
    net = gross - gross * fee_bps // 10000
    out = net * y // (x + net)
    return x + net, y - out, out


def capacity(book):
    """Bounds (VVV) on displayed Coinbase bids within 2% of its midpoint."""
    quote = D(book["bid_quote_usd_by_bps"]["200"])
    best = D(book["top_bids"][0][0])
    lowest = D(book["mid"]) * D("0.98")
    if not 0 < lowest <= best or quote < D(".005"):
        raise ValueError("invalid book")
    # Quote notional was rounded to the nearest cent. Divide by the most
    # expensive/cheapest possible price to bound unrounded token capacity.
    return (quote-D(".005")) / best, (quote+D(".005")) / lowest


def run(s, weeks, share, renew_every):
    if not isinstance(renew_every, int) or renew_every <= 0:
        raise ValueError("renewal interval must be a positive number of days")
    days = schedule(weeks, share)
    p = s["pool"]
    start_x, start_y, fee = int(p["vvv_wei"]), int(p["weth_wei"]), p["fee_bps"]
    out = gross = cex = 0
    outside_lo = outside_hi = D(0)
    with localcontext() as ctx:
        ctx.prec = 70
        lo, hi = capacity(s["cex"])
        for begin in range(0, len(days), renew_every):
            x, y = start_x, start_y
            group_cex = 0
            for c, d in days[begin:begin+renew_every]:
                x, y, bought = swap(x, y, fee, d)
                out += bought
                gross += d
                group_cex += c
            cex += group_cex
            group_base = D(group_cex)/UNIT
            outside_lo += max(D(0), group_base-hi)
            outside_hi += max(D(0), group_base-lo)
        loss = None if not gross else 100*(1-D(out*start_x)/D(gross*start_y))
        return dict(cex_units=cex, dex_units=gross, weth_units=out,
                    shortfall_pct=loss, outside_lo=outside_lo, outside_hi=outside_hi)


def display(s):
    print("# Same daily unlock sales, different liquidity renewal assumptions\n")
    print("Every scenario offers 100% of scheduled unlocks in equal daily portions. "
          "Each renewal restores both venues to the archived Dec 16 snapshot. "
          "Neither the resets nor the venue splits were observed. Outside-band "
          "VVV is the portion not covered by the frozen Coinbase 2% bid band, "
          "not a failed trade. No extrapolation beyond that band.\n")
    for title, weeks in [("First week", s["weekly"][:1]), ("Full twelve weeks", s["weekly"])]:
        print(f"## {title}\n")
        print("| CEX / DEX | Reset interval | DEX offered VVV | DEX WETH out | "
              "DEX average shortfall | CEX offered VVV | CEX outside 2%: bounded VVV |")
        print("|---|---|---:|---:|---:|---:|---:|")
        for share in (0, 5000, 8000, 10000):
            for interval in sorted({1, 2, 7, len(weeks)*7}):
                r = run(s, weeks, share, interval)
                # Outward rounding keeps displayed CEX bounds conservative.
                low = int(r['outside_lo'].to_integral_value(rounding='ROUND_FLOOR'))
                high = int(r['outside_hi'].to_integral_value(rounding='ROUND_CEILING'))
                loss = r['shortfall_pct']
                loss = f"{loss:.4f}%" if loss is not None else "n/a"
                reset = "none within horizon" if interval == len(weeks)*7 else f"{interval}d"
                print(f"| {share//100}/{100-share//100} | {reset} | "
                      f"{D(r['dex_units'])/UNIT:,.3f} | {D(r['weth_units'])/UNIT:,.4f} | "
                      f"{loss} | {D(r['cex_units'])/UNIT:,.3f} | {low:,}–{high:,} |")
        if title == "First week":
            print()


if __name__ == "__main__":
    display(json.loads((HERE / "snapshot.json").read_text()))
