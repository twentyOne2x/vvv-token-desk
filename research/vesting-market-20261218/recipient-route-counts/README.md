# Which recipients used DEX-classified or exchange-routed first hops?

This counts addresses in the frozen 38-recipient Token Desk cohort, not flows or executions. Inputs: Git `8ee3e7d505f29abb9e4693c6fda1a11e5a7ee5e2` at observation cutoff Base block 71,171,549. An address gets one vote in each panel for which it has a positive receipt. Stream-only and upfront-only **lot-source** panels overlap in the people represented: 33 addresses received stream withdrawals, 17 received upfront allocations and 12 received both. Only dispositions attributed to the panel's lot source contribute flags. The combined panel takes the union rather than adding panel counts. FIFO lot source is a convention, not a way to trace individual fungible tokens.

| Recipients and evidence rule | DEX flag only | Exchange flag only | Both | Neither |
|---|---:|---:|---:|---:|
| 38 combined: all archived DEX and exchange with inferred forwarders | 19 | 3 | 3 | 13 |
| 38 combined: all archived DEX and directly labeled exchange only | 22 | 2 | 0 | 14 |
| 38 combined: exact-measured DEX label and exchange with inferred forwarders | 12 | 4 | 2 | 20 |
| 33 stream-funded: all archived stream DEX and exchange with inferred forwarders | 13 | 3 | 2 | 15 |

The two DEX flags are (1) any positive archived `dex` first disposition or (2) a `dex` first disposition with exactly one distinct counterleg classification for its recipient/transaction/destination, note exactly `measured` after trimming and case normalization, and a nonblank return asset. Exact duplicate classifications do not add votes and do **not** make a receipt verify; the column is stricter than the descriptive archive flag, not the transaction selection rule in [the pool study](../mixed-address-protocol.md). Conflicting classifications, missing labels, inferred labels and annotated notes such as router measurement are excluded from this exact-note flag. The archive only preserves the asset label, not a return amount.

The exchange flag distinguishes directly exchange-labeled transfers (archive `cex`) from a broader proxy that also admits inferred deposit forwarders (`cex_deposit`). Transfers do not prove any sale on a centralized exchange. Both flags may arise on separate first hops. “Only” means only of the two flags, and “neither” includes recipients with no qualifying positive lot dispositions as well as staking, onward transfers or unobserved activity. Counts do not generalize to all VVV holders, beneficial owners or venues.

## Offline replay

From this directory, run `python3 replay.py | diff -u frame.json -`. `python3 -m unittest -v` checks whole-address deduplication and cross-panel union, ambiguous or missing labels, optional inferred forwarders, exhaustive disjoint bins, the funded-address denominator and a byte-for-byte CLI replay. Only archived objects are read; nothing contacts a chain or market.
