"""Offline receipt and fixed-window evidence for the preregistered rank-two case."""
import argparse
import json
from datetime import datetime, timezone
from decimal import Decimal
from sale_window import POOL, ROOT, TOKEN, U, USDC, WETH, quote, read_pinned_window, require, verify_states
from stream_select import select

LOCK = json.loads((ROOT / "stream-rank-two-selection.json").read_text())
PATH = ROOT / "stream-rank-two-window.json"
TX = "0xbe2db0e5206c8f5e6b240a53e60061bbc8b5575519c1900b741dfa6dcaa88872"
BLOCK, UTC = 36187076, 1759163499
SIZE = 2172177261444857240964
FACTORY = "0x420dd381b31aef6683db6b902084cb0ffece40da"
HASHES = (
    "0x26a5249bbbc0a6ae7d4372c2dec0146453b39e64085349a694b2e3b5e14f2054",
    "0x5b28fd3ad7297baa1acb0b51821f38a5780f8610f5e8be978e3ab5d89caa3020",
    "0xaf8297533f8e10b431fbe23f7751e97911f7dcb433520deae52e35ec8c4a643d",
    "0x9a64ec47c4ee95cd5639238c442feacc43b3621df02dd779a19d06e3ac74e69c",
    "0x7ea21872eb5ccdd18e8d82cf5c5cb24368312e07994065db6a47cbd487dc20c0",
)


def collect_window():
    return read_pinned_window(TX, BLOCK, HASHES, SIZE)


def analyze(d):
    counts, candidates = select()
    require(counts == LOCK["counts"] and len(candidates) >= 2 and
            LOCK["rank"] == 2 and candidates[1]["tx"] == LOCK["tx"] == TX,
            "changed rank or denominator")
    c = candidates[1]
    require(c["asset"] == LOCK["asset"] == "USDC" and c["utc"] == LOCK["archive_utc"]
            and abs(Decimal(c["amount"]) - Decimal(SIZE)/U) <= Decimal("0.0001"),
            "archive attribution")
    require((d["chain_id"], d["pool"], d["token0"], d["token1"], d["factory"], d["tx"]) ==
            (8453, POOL, WETH, TOKEN, FACTORY, TX) and d["tx_index"] == LOCK["tx_index"] == 82
            and LOCK["block"] == BLOCK and LOCK["hash"] == HASHES[1], "receipt identity")
    require([e[:2] for e in d["events"]] == [[594, "Fees"], [595, "Sync"], [596, "Swap"]],
            "target events")
    (fy, fee), (post_y, post_x), (iy, ix, out, ox) = [e[2] for e in d["events"]]
    require(iy == ox == fy == 0 and ix == SIZE == int(LOCK["gross_vvv_wei"])
            and fee == SIZE*30//10000 and out == 992464582998228346, "direction or fee")
    router = "0x01d40099fcd87c018969b0e8d4ab1633fb34763c"
    other_pool = "0xdbc6998296caa1652a810dc8d3baf4a8294330f1"
    fees = "0xa283db1adeda9692653ec9c2db135cbf6c2ede62"
    wallet = c["recipient"]
    require(int(LOCK["payout_usdc_micro"]) == 4133215395 and d["transfers"] == [
        [591, TOKEN, wallet, POOL, SIZE],
        [592, WETH, POOL, router, out],
        [593, TOKEN, POOL, fees, fee],
        [598, USDC, other_pool, wallet, 4133215395],
        [599, WETH, router, other_pool, out],
    ], "unreconciled transfers or terminal recipient")
    pre_y, pre_x = post_y + out, post_x - SIZE + fee
    require(quote(SIZE, pre_y, pre_x, 30) == out, "event-implied fill")
    verify_states(d["states"], SIZE, BLOCK, HASHES, UTC)
    return (pre_y, pre_x), (post_y, post_x), out


def render_table(d):
    pre, post, out = analyze(d)
    dec = lambda value: Decimal(value) / U
    rows = ["| Observation (UTC) | WETH reserve | VVV reserve | WETH quote/fill | vs fill |",
            "|---|---:|---:|---:|---:|"]
    def row(label, reserves, q):
        rows.append(f"| {label} | {dec(reserves[0]):,.9f} | {dec(reserves[1]):,.9f} | "
                    f"{dec(q):.12f} | {Decimal(100)*(q-out)/out:+.6f}% |")
    for n, state in enumerate(d["states"]):
        if n == 1:
            row("Pre-swap (imputed reserves; actual fill)", pre, out)
            row("Post-swap Sync (calculated quote)", post, quote(SIZE, *post, 30))
        t = datetime.fromtimestamp(state["unix"], timezone.utc).strftime("%H:%M:%S")
        row(f"{state['block']:,} close {t}", (state["weth"], state["vvv"]), state["quote_weth"])
    return "\n".join(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify-public", action="store_true", help="compare saved evidence to the five explicit historical Base blocks")
    args = p.parse_args()
    saved = json.loads(PATH.read_text())
    if args.verify_public:
        require(collect_window() == saved, "archival RPC and local data differ")
    print(render_table(saved))
