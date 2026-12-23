"""First preregistered stream-attributed receipt; no network unless explicitly requested."""
import argparse
import json
from decimal import Decimal
from sale_window import (POOL, TOKEN, USDC, WETH, ROOT, U, quote, read_pinned_window,
                         require, verify_states)
from stream_select import select


LOCK = json.loads((ROOT/"stream-window-selection.json").read_text())
TX, BLOCK, SIZE = LOCK["tx"], LOCK["block"], 100 * U
DIEM = "0xf4d97f2da56e8c3098f3a8d538db630a2606a024"
HASHES = (
    "0xf1021c233cedfb66c7bb87951a94d50ec91bb7b84dc308243d4eb2d06d128c76",
    "0x76709301d4a9ee3fd32bb91028cbef6b60d0cccc8159cd09a7f60672caf24394",
    "0x5afecc65c42af0bf3d9e1baa1950da8fc73ca4fa8f4690b8fc0a8f9f5ea7734b",
    "0xe814a8887869595d956ccf5eb2bb7354310a014076a4bf6f05e2751885e9d3a0",
    "0xca763fb57d1d7022029f8544bfdeca1214c75a1c0b890f22aecfb1125852b9b0",
)
PATH = ROOT/"stream-window.json"


def collect_window():
    return read_pinned_window(TX,BLOCK,HASHES,SIZE,extra_tokens=(DIEM,))


def analyze(d):
    counts,eligible=select()
    require(counts == LOCK["counts"] and LOCK["k"] == 1 and not LOCK["excluded_receipts"]
            and eligible[0]["tx"] == TX and eligible[0]["asset"] == LOCK["asset"] == "DIEM", "locked selection")
    require((d["chain_id"],d["pool"],d["token0"],d["token1"],d["tx"],d["tx_index"]) ==
            (8453,POOL,WETH,TOKEN,TX,LOCK["tx_index"]) and LOCK["hash"] == HASHES[1], "identity")
    require([e[:2] for e in d["events"]] == [[158,"Fees"],[159,"Sync"],[160,"Swap"]], "event order/count")
    (fy,fx),(py,px),(iy,ix,oy,ox) = [e[2] for e in d["events"]]
    require(iy == ox == fy == 0 and ix == SIZE and 0 < fx < ix and oy > 0 and
            abs(Decimal(ix)/U - Decimal(eligible[0]["amount"])) <= Decimal("0.0001"), "lot/receipt")
    flows={i:(tok,s,t,v) for i,tok,s,t,v in d["transfers"]}
    wallet=eligible[0]["recipient"]; router=flows[156][2]
    require(flows[155] == (TOKEN,wallet,POOL,ix) and flows[156] == (WETH,POOL,router,oy)
            and flows[157][:2] == (TOKEN,POOL) and flows[157][3] == fx
            and flows[162] == (WETH,router,flows[161][1],oy)
            and flows[161] == (USDC,flows[161][1],router,341565149)
            and flows[165] == (USDC,router,flows[164][1],341565149)
            and flows[164] == (DIEM,flows[164][1],wallet,1678810581561381866), "asset or route")
    before_y, before_x = py+oy, px-ix+fx
    verify_states(d["states"],SIZE,BLOCK,HASHES,1755819397)
    fee,rem = divmod(fx*10000,ix)
    require(rem == 0 and fee == 30 and quote(SIZE,before_y,before_x,fee) == oy, "event-implied fill")
    return before_y,before_x,py,px,oy,fee


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-public",action="store_true",help="compare fixture to bounded historical Base reads")
    args=parser.parse_args()
    saved=json.loads(PATH.read_text())
    if args.verify_public: require(collect_window() == saved,"archival RPC and local data differ")
    y,x,py,px,out,fee=analyze(saved)
    def row(label,y,x,v):
        print(f"{label:19} {Decimal(y)/U:18.9f} {Decimal(x)/U:20.9f} {Decimal(v)/U:16.12f} {Decimal(100)*(v-out)/out:+10.6f}%")
    print("sample                            WETH                  VVV     100-VVV→WETH     vs fill")
    for n,s in enumerate(saved["states"]):
        if n==1:
            row("pre, imputed / fill",y,x,out)
            row("post-Sync (quote*)",py,px,quote(SIZE,py,px,fee))
        row(f"{s['block']} close",s["weth"],s["vvv"],s["quote_weth"])
    print("*Post-event quote calculated using the receipt-implied fee; block-close quotes are contract reads.")


if __name__=="__main__":
    main()
