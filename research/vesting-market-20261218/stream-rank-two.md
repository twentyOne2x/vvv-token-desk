# Rank-two stream case: a routed DEX sale paid the recipient in USDC

On September 29, 2025, the [preselected Base transaction](https://basescan.org/tx/0xbe2db0e5206c8f5e6b240a53e60061bbc8b5575519c1900b741dfa6dcaa88872) exchanged **2,172.177261444857240964 VVV for 4,133.215395 USDC**, credited directly to the same address that supplied the VVV. The target [Aerodrome Basic pool](https://basescan.org/address/0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce) paid **0.992464582998228346 WETH**, all forwarded to the pool paying USDC. Unlike the [rank-one DIEM conversion](stream-window.md), USDC was the recipient’s terminal token in this transaction. That is DEX sale evidence, not proof of fiat withdrawal or trading on a CEX.

### Did the same-size pool quote return to the original fill?

Not at the observed closing blocks. It was **0.2145% below** the WETH fill at block close and one minute later, **0.1704% below** after five minutes, and **1.2201% below** after thirty. The five-minute quote improved relative to the one-minute quote; “never recovered” between those endpoints would overstate the evidence. These are quotes for another identical VVV input, not actual follow-up sales or USDC prices. Only the recorded original fill was executed here.

The first-leg event matters: the after-swap Sync implies a quote of **0.990329043694670275 WETH**, whereas the end-of-block quote was **0.990335782759016104 WETH**. The reserve pairs are genuinely different. The preceding block close happens to match the event-implied pre-swap reserves; neither that match nor later equal snapshots proves inactivity between readings.

| Observation (UTC) | WETH reserve | VVV reserve | WETH quote/fill | vs fill |
|---|---:|---:|---:|---:|
| 36,187,075 close 16:31:37 | 921.477982919 | 2,008,594.939740463 | 0.992464582998 | +0.000000% |
| Pre-swap (imputed reserves; actual fill) | 921.477982919 | 2,008,594.939740463 | 0.992464582998 | +0.000000% |
| Post-swap Sync (calculated quote) | 920.485518336 | 2,010,760.600470123 | 0.990329043695 | -0.215175% |
| 36,187,076 close 16:31:39 | 920.488651911 | 2,010,753.755336529 | 0.990335782759 | -0.214496% |
| 36,187,106 close 16:32:39 | 920.488651911 | 2,010,753.755336529 | 0.990335782759 | -0.214496% |
| 36,187,226 close 16:36:39 | 920.692304140 | 2,010,308.987324036 | 0.990773806322 | -0.170361% |
| 36,187,976 close 17:01:39 | 915.841154008 | 2,020,978.751661555 | 0.980355732243 | -1.220079% |

### What is independently reproducible?

- **Selection:** the [registration](stream-rank-two-protocol.md) was committed before reading the receipt. That commit is in the private development history, so its timing can’t be checked from this repo. At the #5 baseline, two frozen CSVs yield 45 pool-directed stream hashes, ten pure hashes, nine above or equal to 100 VVV and nine with a single measured counterleg. Fixed chronological rank 2 also happens to be the first USDC-labelled candidate. This is **one** observation, not two. No substitution was allowed. FIFO stream attribution is the ledger’s convention, not a tracing of individual fungible tokens.
- **Receipt:** the receipt was locked before the subsequent-state reads, also in the private history. In Base block 36,187,076, transaction index 82, logs 591–596 show the sender's VVV input, WETH output, 6.516531784334571722 VVV fee, and the sole Fees, Sync and Swap sequence in this pool. Log 598 credits the sender with USDC; log 599 routes all 0.992464582998228346 WETH into the pool making that payment. The pool fee is rounded down in wei at 30 basis points. Actual recipient proceeds were read in USDC's six-decimal units, not converted from a quote.
- **Sampling:** five explicit Base block hashes and actual timestamps are frozen [in the fixture](stream-rank-two-window.json). Contract quotes reconcile to the wei with the integer reserve formula. The Sync line above is calculated from event reserves; block-close rows use historical contract reads, not end-of-day estimates.
- **Limits:** two stream examples with different sizes, dates, and terminal assets plus one [upfront case](sale-window.md) cannot identify a causal stream effect, CEX/DEX split, general price impact, or typical time to replenish depth. No cross-venue order books, between-sample maxima, fiat off-ramp, or LP flow was measured. Do not translate these observations into a reset rule for the unlock simulation.

From this directory, `python3 stream_rank_two.py` reproduces the table offline; `python3 -m unittest -v test_stream_rank_two test_stream_window test_sale_window test_refill` exercises current and prior cases. Optional `python3 stream_rank_two.py --verify-public` checks the same receipt and five pinned blocks against the [official Base RPC](https://docs.base.org/base-chain/api-reference/ethereum-json-rpc-api/eth_call). No latest-state fallback, paid service, order, signing, or monitoring. The live desk is unchanged.
