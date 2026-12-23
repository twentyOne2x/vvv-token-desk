# VVV: where vesting went, and what if every unlock sold?

**Independent research snapshot, not an execution tool.** This folder is not part of the public desk build. It adds a reproducible unlock-only gross-sell scenario to the existing desk rather than replacing its model. It uses public on-chain and public market data, and contains no Gemini conversation, keys, or account records.

## Historical answer: not always an exchange withdrawal

Venice (VVV) on [Base](https://basescan.org/token/0xacfe6019ed1a7dc6f7b508c02d1b04ec88cc21bf) is the asset. We followed the desk's 38 in-scope recipients, 41 Sablier streams and upfront launch allocations, from genesis up to Base block **71,171,549, Dec 16 2026 12:38:05 UTC**. The denominator is VVV received by this cohort, not all supply or market trading volume. Fungible tokens are attributed to incoming lots **first-in, first-out**, a convention, not proof of intent or beneficial ownership.

| First disposition | Stream withdrawals (7,417,689 VVV) | Upfront allocations (2,860,387 VVV) |
|---|---:|---:|
| DEX-classified flows (grades below) | **504,569 (6.80%)** | **642,783 (22.47%)** |
| To an address labeled as an exchange | 58,369 | 0 |
| To an inferred exchange-deposit forwarder | 106,181 | 50,979 |
| Together: exchange-routed transfer proxy, **not an observed sale** | **164,550 (2.22%)** | **50,979 (1.78%)** |

Across both cohorts: **1,147,352** VVV in the DEX class versus **215,529** exchange-routed VVV. The combined sample still had **4.95m staked** and **3.57m passed onward**, so a venue split among final sales is not identifiable. The existing two-hop analysis also found up to about **922k** downstream exchange-directed volume after capping each candidate by what it was fed. That is a tracing proxy: wallets can mix inflows, and funds can move again. Do not sum it with first-hop sales or call it additional confirmed exchange selling. The original DEX classifier excludes recognizable LP/vault/mVVV receipts, but the evidence is not uniform. Of 504,569 stream VVV in that class, **454,095** were linked to a named counterasset and a recognized archive note without an inference flag, **41,042** had an inferred venue or unwrapped ETH leg, and **9,432** had unresolved counterasset evidence. In the upfront class, those figures are 409,291 / 233,492 / 0. Across the grades the named return asset was **USDC for 454,898 stream VVV** and **328,935 upfront VVV**; do not add these to the grade amounts. **8,063 stream VVV** were assigned a DIEM counterasset label, not a cash or stablecoin label. All of these are amounts of VVV input, not amounts received. The slice stores labels and notes, not counterasset quantities. Source grade is not independent receipt verification; separately reproduced examples follow. The six deposit-forwarder labels use a ≥90% outgoing-to-one-exchange heuristic, not exchange customer records.

Three original Base receipts independently checked:
- [500 VVV out / 7,482.184280 USDC back to the same recipient](https://basescan.org/tx/0x6009eda1f72ffee9cd6d3d6fe9a339ca7e7914dadbed70d40992280639b2d885), upfront lot, January 27 2025, block 25,609,251.
- [2,000 VVV out / 51.953966697133195718 DIEM back](https://basescan.org/tx/0x8b25d4e755f16e7c3d54ec01e4ad7deeff859436643cda234c165bf1da96dc08), streaming lot, August 20 2025, block 34,468,729. Token-for-token DEX swap; not a stablecoin sale.
- [343.610078166502312500 VVV sent to an exchange-labeled address](https://basescan.org/tx/0xedcc975327be555755c146007daaeb87b8325a6d8af58f44f9e54847ae906e56), February 28 2026, block 42,765,572. The receipt contains one transfer; labels are off-chain metadata. No corresponding CEX fill is observable.

## Forward stress: unlock ≠ emission ≠ burn

[Default output](default-replay.md) gives all 12 weeks, 100% sale pressure on released vesting tokens, and 0/50/80/100% CEX sensitivity. Dec 21 to March 14 inclusive: **526,582 existing VVV** become available under the frozen stream schedule. Separately, announced rate changes imply **377,534 emitted**; a flat trailing-rate economic-burn scenario removes **171,390**. Effective supply grows by **206,145** (unrounded calculations), while sell pressure attributable solely to unlocking remains **526,582**, even if burn volume changes. A transfer to Venice's sink can reduce effective supply without reducing ERC-20 totalSupply. Burning DIEM to free sVVV is not a VVV supply burn and is not included here. Unknown warrant/grant dates are not imputed. Future stream cancellations, new streams, new mint rates, or changes in project buybacks alter projections. Vested amounts become *available*; actual historical withdrawals can lag release.

First full week: **93,159.762 VVV**, then about **3,836 VVV** in the week starting Feb 1 after the main January stream ends. Static 80% CEX / 20% DEX illustration:
- One equal day of the first week: **10,647 VVV** fits in the historical Coinbase USD bids inside 2% of midpoint. **2,662 VVV** into one Aerodrome VVV/WETH pool implies **2.89%** average shortfall versus its pretrade, no-fee spot (including the pool's 86 bp fee).
- Whole week simultaneously: **74,528 VVV** exceeds the observed Coinbase 2% band; **18,632 VVV** into that pool implies **13.51%** shortfall. No fabricated Coinbase fill price beyond available depth.

Both venues are frozen at **2026-12-16 12:41:50 UTC**. Coinbase spot excludes futures and user-specific fees; Coinbase saved the full summary notional but only the top 25 raw price levels. Above those levels, we prove bands using conservative bounds, not fake exact prices. Aerodrome is a single volatile Basic pool quoting WETH, **not** an aggregate of DEXs or their optimal routes. We verify its reserve math against the contract's own quotes from the same historical Base block for 1, 1,000 and 10,000 VVV. This is a market-impact stress, not a future price forecast; no orders or signatures. It ignores CEX replenishment/cancellations, cross-venue arbitrage, routing, gas, later price changes, selective execution and AMM LP changes. Unlocks, emissions, purchased-for-burn demand and sink transfers stay separate. Burn scenario is a supply sink, *not* an assumed equal market buy on each day.

## Reproduce / handoff

From this directory, Python 3 standard library only:
```bash
python3 verify.py
python3 -m unittest -v test_counterleg_evidence
python3 replay.py
python3 replay.py --cex-bps 0,5000,8000,10000 --burn-multiple 0
python3 replay.py --burn-multiple 2
```
- `source/*.csv.gz`: original, losslessly compressed FIFO lot ledger, recipient summary and weekly calendar from the public-data worker packets. The fourth file, `dex-counterlegs.csv.gz`, is the public five-column slice (`recipient,tx,destination,asset_back,note`) of SUPPLY-3's first-hop DEX classification records. It joins to FIFO by recipient/transaction/destination, using one unique normalized counterasset/note pair. Only the six named note forms in the frozen archive can support a named asset or inferred grade; blank, missing, conflicting and unsupported combinations remain unresolved, as does a WETH-unwrapping note that does not label the return as ETH. Repeated identical classifications do not multiply input amounts. The first-hop FIFO rows are the amount ledger; they are not deduplicated by transaction since a disposition can consume multiple lots or origins. `verify.py` recomputes every grade and return-asset total from saved input, without querying receipts. The unsliced source hash is in `snapshot.json`. SHA-256 in `snapshot.json` applies to the **uncompressed** originals. Staking, as-yet-held and onward transfers are not treated as sold.
- `collect.py <existing-pump-workers-directory>`: optional read-only reproduction from SUPPLY-3, SUPPLY-8 and MARKET-7 plus archival Base RPC. Writes JSON to stdout; the offline replay requires no host or network. If the archival RPC can't answer, keep the frozen file; do not silently substitute current chain state. Source archive originals keep all decimals supplied by prior researchers; no blockchain-wei precision claimed for CSV-derived FIFO attribution.
- `snapshot.json`: sortable source hashes, public receipt transfers, archived Coinbase levels/bands and the validated [pool](https://basescan.org/address/0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce) state. SUPPLY-3 source worker patch SHA-256: `19571c17e18b2d2d413e0d6ffb9fda7ef62e7b82578ad8eeed41ee4e0ffd5793`.
- Desk baseline before this increment: `4982d12ac2e9bfa2519fb7eff3ffb451312497bd`. The [existing live desk](https://vvv-token-desk.vercel.app/) is a separate deliverable: no redeploy is performed here. Next proof worth collecting: refresh the stream schedule to a new explicit block, and repeat venue samples across dates/times and multiple concentrated pools/spot CEXs before claiming a typical market-wide impact.
- Primary references: [Venice on VVV](https://venice.ai/blog/introducing-the-venice-token-vvv), [Venice on DIEM and staking](https://github.com/veniceai/api-docs/blob/main/overview/vvv-diem.mdx), [Coinbase Exchange order books](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-book), [Aerodrome pool source](https://github.com/aerodrome-finance/contracts/blob/main/contracts/Pool.sol).

## Follow-up: does selling the same daily amount avoid the weekly hit?

Only if the market restores depth between trades. [Full liquidity-renewal sensitivity](liquidity-renewal.md) holds each day’s offered amounts fixed, then changes *only* when the frozen Dec 16 reserves and bids are reset. At an assumed 80% Coinbase / 20% Aerodrome split for Dec 21–27, the same 18,631.952 VVV scheduled for the pool produces **320.4169 WETH** with a full daily reset, **314.9083 WETH** with a reset every second day, or **285.3714 WETH** with no reset during the week. Shortfalls versus the initial pool spot are **2.8892%, 4.5587% and 13.5106%**, respectively, including the archived 86 bp fee. Smaller daily trades alone do not ensure the first outcome.

On the Coinbase leg, the corresponding portion of 74,527.810 VVV not covered by the displayed 2% bid band is **0**, **27,111–27,841**, or **62,271–62,515 VVV**, respectively. These are conservative quantity bounds, not fill prices. For each renewal window, divide rounded USD bid notional (allowing ±$0.005) by best bid and minimum band price to bound VVV capacity. Subtract that from offered size, floor at zero, and add each window’s excess. No unsold amount is rerouted or rolled forward; the measure is offered size outside the snapshot band, not failed trades. Coinbase fees, gas, WETH/USD conversion, unobserved venues, trading outside that band and execution by arbitrageurs are not modeled.

The full 84-day replay does **not** silently refresh the market every Monday. Reset cadence is continuous from day one. A reset is an artificial restoration to the *same* archived state; between resets the model depletes reserves and keeps all previous demand against the same Coinbase band. For the volatile pool, per-swap fees are taken out before updating reserves, as in [Aerodrome’s Pool contract](https://github.com/aerodrome-finance/contracts/blob/main/contracts/Pool.sol). The three existing single-swap contract quotes check the base formula. No calendar date, probability or likelihood is assigned to replenishment. These scenarios are not real-world best/worst bounds: liquidity could worsen below the no-reset snapshot or exceed the daily-reset case. Mint and economic burn remain separate from this unlock-only stress.

Reproduce offline with `python3 refill.py` and `python3 -m unittest -v test_refill` in this directory. The test suite also checks the report byte-for-byte, weekly and venue conservation, fee handling, all three archived swap probes, Coinbase bounds and no seven-day reset in the 84-day no-renewal case. Useful next evidence: compare the original MARKET/MS-1 depth observations from multiple timestamps before treating a renewal interval as empirical; daily trading volume alone cannot establish intraday bid replenishment. No website or public desk build is changed.

[Follow-up observed markets](market-observations.md): a Dec 18 pair from public endpoints adds an independent Coinbase book and the same Aerodrome pool, plus a Dec 17 pool-only cross-check. It shows different states, not measured replenishment after a known sale.

[Observed sale window](sale-window.md): the archived 500-VVV sale crossed this exact pool in January 2025. Its same-size WETH quote exceeded the fill at +1 minute and was lower again at +5 and +30. One routed sale is not a refill model.

[First eligible stream-attributed window](stream-window.md): the outcome-blind August 2025 case converted 100 VVV to DIEM via WETH and USDC. The modeled pool’s same-size WETH quote did not regain the original fill at +1, +5 or +30 minutes.

[Second stream case](stream-rank-two.md): 2,172.1773 stream-attributed VVV routed to 4,133.215395 USDC. The target pool’s same-size WETH quote partially improved at five minutes but was below the fill at all three checkpoints. Its event Sync and sale-block close differ.

- [Mixed-lot address-expansion check](mixed-address-result.md): registered selection and offline replay; no new recipient addresses.

- [Recipient-address route counts](recipient-route-counts/README.md): DEX-classified first hops vs exchange-routed transfer flags, with evidence sensitivities.

- [First-hop route-volume concentration](route-volume-concentration/README.md): common-address exclusion and route evidence sensitivity.

- [Independent CEX and DEX renewal timing](independent-reset-timing/README.md): archived mechanical off-diagonal scenario, not a measured refill rate.
