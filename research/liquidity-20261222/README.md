# VVV venue analysis · 22 December 2026

Start with VVV-liquidity-plan.md. This independent study covers public Base addresses. Their owners remain unidentified.

- 38-recipients.csv gives one row per allocation address. The direct_ prefix means upfront allocations. coinbase_label and forwarder_inferred are disjoint. passed_on covers the external passed class. The old recipient summary includes onward transfers to other recipients as well.
- route-lots.csv contains 741 FIFO-attributed lots in 603 transactions. Sum vvv only. receipt_out_vvv repeats when several lots share a transfer. Same-wallet asset and event checks are overlapping subsets. Addresses and transaction links are on Base.
- breakdown.csv includes calendar windows intersecting Dec 16 through the midday cutoff. No later wallet activity is included.
- markets.csv contains the Dec 22 snapshot. Depth bands are cumulative. venue_bid2.csv, depth_summary.csv and snapshots.csv preserve the Dec 17 and 18 comparisons. Use A_cex_spot_core and B_dex_base_dollar for physical liquidity.
- scenarios.csv records gross Coinbase cash and the WETH mark after the pool fee. Average discounts use each venue's own mid and filled quantity. aero_last_discount_pct is the underlying marginal price change. Check aero_unfilled_at_20pct before comparing the full-week case.
- The Dec 22 book and pool state are in books.json.gz. coinbase_spot.json.gz and base_pools.json.gz are the Dec 18 inputs. quote-calls.json preserves read-only pool, fee and WETH balance checks. No trades were placed.
- The FIFO inputs come from research/vesting-market-20261218/source.

## Reproduction

In the extracted folder, use Python 3.10 or later with the standard library. The wallet attribution below runs offline. The walk reuses captured Base calls, keyed by block, target and calldata. Both replays are offline. The script uses the captured books. It does not generate a current price.

    mkdir replay
    OUT=replay python3 matrix.py
    OUT=replay python3 walk.py

retrieve.py and depth.py preserve the original acquisition code. They require network access. Rerunning depth.py takes a new snapshot. The receipt archive contains normalized transfers, selected event identifiers and full receipt digests. It omits unrelated event data.
