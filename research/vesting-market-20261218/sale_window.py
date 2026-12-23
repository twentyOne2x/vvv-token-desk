"""One preselected historic receipt and five pinned Base block states. Offline by default."""
import argparse
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from collect import POOL, TOKEN, TRANSFER, WETH, rpc

ROOT = Path(__file__).resolve().parent
TX = "0x6009eda1f72ffee9cd6d3d6fe9a339ca7e7914dadbed70d40992280639b2d885"
B = 25609251
OFFSETS = (-1, 0, 30, 150, 900)
HASHES = (
    "0x6cda5d327e1f5ad45021609dd35971dcb10439abf287b09132f5e978346a0bf1",
    "0x72e84c1d2effcefa922ad80cfef2d4385801b0cd73d4131d9297317dd2c10439",
    "0x5ad70c3c7f91e2a99fa852fe9a8111164b7aaa9864e3d0185884ef29a6dfcd89",
    "0x7bcc536511804cd57c3258ccbdeb878c0eff21e67dbc3705656e1f15cb3533a2",
    "0x2c6651738eb9eb3d3f056d3fcb99003e0a64bc871edca3fe27aedf7d05145559",
)
EVENTS = {
    "0x112c256902bf554b6ed882d2936687aaeb4225e8cd5b51303c90ca6cf43a8602": "Fees",
    "0xcf2aa50876cdfbb541206f89af0ee78d44a2abf8d328e37fa4917f982149848a": "Sync",
    "0xb3e2773606abfd36b5bd91394b3a54d1398336c65005baf7bf7a05efeffaf75b": "Swap",
}
U = 10**18
SIZE = 500 * U
USDC = "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
PATH = ROOT / "sale-window.json"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def words(data):
    require(data.startswith("0x") and (len(data)-2) % 64 == 0, "malformed ABI words")
    return [int(data[i:i+64], 16) for i in range(2, len(data), 64)]


def read_pinned_window(tx, trade_block, hashes, size, extra_tokens=()):
    require(int(rpc("eth_chainId", []), 16) == 8453, "not Base")
    receipt = rpc("eth_getTransactionReceipt", [tx])
    require(receipt and receipt["transactionHash"].lower() == tx and receipt["status"] == "0x1"
            and int(receipt["blockNumber"], 16) == trade_block and receipt["blockHash"].lower() == hashes[1], "receipt mismatch")
    events, transfers = [], []
    for log in receipt["logs"]:
        require(log["blockHash"].lower() == hashes[1] and log["transactionHash"].lower() == tx
                and not log.get("removed",False), "removed/wrong receipt log")
        addr, topics = log["address"].lower(), log["topics"]
        ix = int(log["logIndex"], 16)
        if addr == POOL:
            require(topics[0] in EVENTS, "unexpected event from target pool")
            events.append([ix, EVENTS[topics[0]], words(log["data"])])
        if addr in (WETH, TOKEN, USDC, *extra_tokens) and len(topics) == 3 and topics[0] == TRANSFER:
            transfers.append([ix, addr, "0x"+topics[1][-40:].lower(), "0x"+topics[2][-40:].lower(), words(log["data"])[0]])
    def call(to, data, block):
        return rpc("eth_call", [{"to": to, "data": data}, hex(block)])
    def address(to, selector):
        return "0x" + call(to, selector, trade_block)[-40:].lower()
    require(address(POOL, "0x0dfe1681") == WETH and address(POOL,"0xd21220a7") == TOKEN
            and int(call(POOL,"0x22be3de1",trade_block),16) == 0, "unexpected tokens or curve")
    factory = address(POOL, "0xc45a0155")
    states = []
    for delta, expected in zip(OFFSETS, hashes):
        block = trade_block + delta
        def header():
            item = rpc("eth_getBlockByNumber", [hex(block), False])
            require(item["hash"].lower() == expected and int(item["number"],16) == block, "not pinned block")
            return int(item["timestamp"],16)
        stamp = header()
        y, x, _ = words(call(POOL, "0x0902f1ac", block))
        fee = int(call(factory, "0xcc56b2c5"+POOL[2:].zfill(64)+"0"*64, block),16)
        out = int(call(POOL, "0xf140a35a"+format(size,"064x")+TOKEN[2:].zfill(64), block),16)
        require(header() == stamp, "inconsistent block")
        states.append(dict(block=block, hash=expected, unix=stamp, weth=y, vvv=x, fee_bps=fee, quote_weth=out))
    return dict(chain_id=8453, pool=POOL, token0=WETH, token1=TOKEN, factory=factory,
                tx=tx, tx_index=int(receipt["transactionIndex"],16), events=events, transfers=transfers, states=states)



def collect_window():
    return read_pinned_window(TX, B, HASHES, SIZE)


def quote(size, y, x, fee):
    net = size - size * fee // 10000
    return net * y // (x + net)


def verify_states(states, size, block, hashes, trade_unix):
    require(len(states) == len(hashes) == len(OFFSETS), "missing endpoint")
    for s,off,h in zip(states,OFFSETS,hashes):
        require((s["block"],s["hash"],s["unix"]) == (block+off,h,trade_unix+2*off), "endpoint identity/time")
        require(0<s["fee_bps"]<10000 and quote(size,s["weth"],s["vvv"],s["fee_bps"]) == s["quote_weth"], "contract quote mismatch")


def analyze(d):
    require((d["chain_id"],d["pool"],d["token0"],d["token1"],d["tx"]) == (8453,POOL,WETH,TOKEN,TX), "identity")
    pinned = json.loads((ROOT/"snapshot.json").read_text())
    old = next(r for r in pinned["receipts"] if r["tx"] == TX)
    require(old["block"] == B and old["block_hash"] == HASHES[1]
            and pinned["pool"]["address"] == POOL, "incorrect archive linkage")
    require(d["tx_index"] == 162 and [e[:2] for e in d["events"]] == [[283,"Fees"],[284,"Sync"],[285,"Swap"]], "event order")
    (fy,fx),(post_y,post_x),(iy,ix,oy,ox) = [e[2] for e in d["events"]]
    require(iy == ox == fy == 0 and ix == SIZE and 0 < fx < ix and oy > 0, "direction")
    flows = {i: (token,src,dst,amt) for i,token,src,dst,amt in d["transfers"]}
    wallet = old["wallet"]
    require(flows[280] == (TOKEN,wallet,POOL,ix) and flows[281][:2] == (WETH,POOL)
            and flows[281][3] == oy and flows[282][:2] == (TOKEN,POOL) and flows[282][3] == fx
            and flows[286][0] == USDC and flows[286][2:] == (wallet,7482184280)
            and flows[287] == (WETH,flows[281][2],flows[286][1],oy), "route or fees")
    pre_y, pre_x = post_y + oy, post_x - ix + fx
    states = d["states"]
    verify_states(states, SIZE, B, HASHES, 1738007849)
    close = states[1]
    require((close["weth"],close["vvv"]) == (post_y,post_x) and ix*close["fee_bps"]//10000 == fx
            and quote(SIZE,pre_y,pre_x,close["fee_bps"]) == oy, "trade reconciliation")
    return pre_y,pre_x,oy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-public",action="store_true",help="verify against the five explicit historical Base blocks; no latest fallback")
    args = parser.parse_args()
    saved = json.loads(PATH.read_text())
    if args.verify_public:
        require(collect_window() == saved, "archival RPC and local data differ")
    y,x,original = analyze(saved)
    def row(label, y, x, out):
        print(f"{label:29} {Decimal(y)/U:16.9f} {Decimal(x)/U:19.9f} {Decimal(out)/U:15.9f} {Decimal(100)*(out-original)/original:+10.4f}%")
    print("sample                                    WETH                 VVV  500-VVV→WETH   vs fill")
    for i,s in enumerate(saved["states"]):
        if i == 1: row("pre, event-implied / fill", y,x,original)
        t = datetime.fromtimestamp(s["unix"], timezone.utc).strftime("%H:%M:%S")
        row(f"{s['block']} close {t}Z",s["weth"],s["vvv"],s["quote_weth"])


if __name__ == "__main__":
    main()
