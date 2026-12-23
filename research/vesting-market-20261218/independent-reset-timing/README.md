# Independent CEX and DEX reset timing (hypothetical)

[The original model](../liquidity-renewal.md) restores both venues together. [Two historical market observations](../market-observations.md) establish depth at specific times, not a CEX or DEX refill rate. This extension breaks the common reset **assumption** and changes nothing else. The rates below are hypothetical, not estimated from market data or recommended trading parameters.

Use the December 16 snapshot and the same equal daily slices of 100% of scheduled forward vesting plus program unlocks, assigned 80% to CEX and 20% to DEX. Hold the venue split and quantities constant. “Daily” fully restores that venue to its own archived snapshot before each day's slice. “None” does not reset within the displayed horizon. The two same-timing rows for each horizon reproduce the original report; the two different-timing rows are new. No cross-venue replenishment, arbitrage, fill dynamics, repricing, or feedback is implied by running the scenario separately for each venue.

| Horizon | CEX reset | DEX reset | DEX shortfall vs starting pre-fee spot (WETH/VVV) | Offered CEX VVV outside frozen 2% bid band |
|---|---|---|---:|---:|
| 1 week | daily | daily | 2.8892% | 0 |
| 1 week | daily | none | 13.5106% | 0 |
| 1 week | none | daily | 2.8892% | 62,271–62,515 |
| 1 week | none | none | 13.5106% | 62,271–62,515 |
| 12 weeks | daily | daily | 2.7116% | 0 |
| 12 weeks | daily | none | 45.7295% | 0 |
| 12 weeks | none | daily | 2.7116% | 409,008–409,252 |
| 12 weeks | none | none | 45.7295% | 409,008–409,252 |

The DEX metric includes the pool fee and is not a forecast of the token price. The CEX column is an outward-rounded interval for offered volume not covered by the original inside-band bids in the model. Zero means modeled volume is within the bounded displayed capacity, not that anyone would execute at that price or get a fill. No CEX price beyond 2% is estimated. With CEX resetting daily and DEX not resetting, their metrics diverge sharply; that is the point of separating the assumptions, not evidence that either venue actually behaves as modeled.

Run `python3 replay.py | diff -u frame.json -` from this directory. The script verifies both input digests before using the existing archived model, pinned to the original PR #2 merge `bf56786c0c2678242facf75afa28dacadd2b207b`. The unrounded results and offered base units are in [frame.json](frame.json). `python3 -m unittest -v` checks the reported diagonal parity, invariant offer, independent off-diagonals, outward rounding, pin refusal and exact CLI replay. [Rules](protocol.md) were saved to a local Mac file before the result, not independently preregistered. No new order-book or chain calls, prices, orders, wallets, or public-site changes.
