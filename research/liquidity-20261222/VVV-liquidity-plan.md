# If investors exercise all warrants, selling 28% of each unlock would match the modeled burn budget

**July 2027 investor vesting · Analysis dated Dec 22, 2026**

**The grant starts vesting around July 2027.** Series A investors received 1.5m VVV plus eight years to buy another 5m for about $66.5m. After the one-year lock, the grant and exercised tokens vest evenly over three years. Exercise dates and actual sales remain unknown.

| Daily and 30-day comparison | Per day | Per 30 days |
|---|---:|---:|
| Grant alone | 1,370 VVV | 41,096 VVV |
| Grant with full exercise up front | 5,936 VVV | 178,082 VVV |
| Value of full release | **$156k** | **$4.67m** |
| Burn budget in the model | **$44k** | **$1.31m** |
| Other buyers needed if investors sell 60% | $50k | $1.49m |
| Other buyers needed if investors sell 100% | **$112k** | **$3.36m** |

At **$26.25 per VVV**, the grant alone releases $36k a day ($1.08m per 30 days), less than the modeled burns. Full exercise raises that to $156k a day. If investors sell more than 28% of the full release, other buyers have to absorb the difference. Vesting makes tokens available to sell. It does not tell us when investors will sell them.

**Before July, get separate quotes for $1m of bids within 2% of the market price on Coinbase and another $1m on Base.** Cover Coinbase’s $628,342 gap first. Require independent backing and a deadline for restoring bids after a sale. On Base, arrange backup liquidity in case the largest pool thins out.

**A single sale can overwhelm one venue.** Selling 80% of a full week’s release in one order means 33,242 VVV, worth about $971k at the Dec 22 Coinbase price. That trade averaged 5.36% below mid on Coinbase in our simulation. We rounded its size to $1m to set a target for each venue because sellers may use either one.

| Bids on Dec 22 at 11:51 UTC | Bid depth inside 2% | Shortfall to $1m |
|---|---:|---:|
| Coinbase VVV-USD | $371,658 | $628,342 |
| Six spot exchanges together, including Coinbase | $894,058 | $105,942 if the seller can access all six |
| Base, 15 pools | $2,769,984 | $0 |
| Base, excluding the largest pool in a stress case | $253,855 | $746,145 |

The two $1m figures are proposed minimum quoting capacities. They do not specify treasury expenditure or a 50/50 capital split. Coinbase is a subset of the six books. The Base rows describe alternatives. A maker cannot count the same collateral twice.

## Where the historical wallets sent VVV

I checked [the original wallet study](https://vvv-token-desk.vercel.app/t/SUPPLY-3.html) against 603 distinct successful Base receipts covering 741 attributed lots. The archive covers 41 streams on six Sablier contracts and upfront payments through **Dec 16, 2026 at 12:38 UTC**, Base block 71,171,549. There were 33 recipients with withdrawals and 17 with upfront payments, including 12 with both. Of 38 addresses, the research ties 20 strongly to team allocations and infers the other 18 from distribution patterns. The July 2027 investor wallets and their intended execution venues remain unknown.

| First route, in VVV | DEX classified | Of which swap event and asset returned to same wallet | Direct to Coinbase labels | Likely Coinbase forwarders |
|---|---:|---:|---:|---:|
| All allocations | 1,147,352 | 864,209 | 58,369 | 157,160 |
| Stronger 20 addresses only | 882,110 | 825,497 | 58,369 | 127,161 |
| Upfront only | 642,783 | 411,271 | 0 | 50,979 |
| Streams only | 504,569 | 452,938 | 58,369 | 106,181 |
| Streams excluding the single largest DEX wallet | 134,578 | 82,947 | 58,369 | 106,181 |
| All allocations, last 90 calendar dates through cutoff | 28,047 | 19,552 | 6,962 | 57,774 |

Rows are alternative views. Amounts are rounded. In the 38-wallet set, 19 used only DEX routes, three only exchange routes, three both, and 13 neither of the two in their attributed first transfers. Just **two** sent directly to labeled Coinbase addresses. In the 20 stronger addresses, 11 used DEXs and five used exchange routes, including two using both.

**DEX routes led by volume, but one wallet drove most of the stream result.** [One address](https://basescan.org/address/0xa87597a0aad36554a1dec8a09cc4724d99e4d2f8) accounted for 369,990 VVV, or 73.3% of the DEX-classified stream volume. Those transactions had swap events and USDC returning to the same address. Excluding that wallet leaves **134,578 VVV to DEXs versus 164,550 toward Coinbase** from streams. That comparison flips only if the 106,181 VVV sent to likely forwarders count. These figures measure token volume, not transaction counts. With upfront payments included, DEX routing still leads 704,789 to 215,529 VVV after the exclusion. In the last 90 calendar dates, 57,774 of 64,736 VVV sent toward Coinbase relied on the forwarder assumption.

**Most received VVV has no observed sale.** Of 10.28m VVV received, roughly 4.95m remained staked and 3.57m moved to other wallets, including other recipients. Prior work flagged roughly 0.92m of possible subsequent exchange transfers. Funds can commingle. I excluded that estimate from the direct totals. A deposit can be custody, collateral or a transfer for sale. No exchange fill can be inferred.

The address ledger attributes fungible VVV on a first-in, first-out basis. I verified the VVV transfer from each sender to each first destination and checked the attributed totals against transferred amounts. Forwarders are addresses previously observed sending at least 90% of outbound volume to Coinbase. The higher-confidence DEX screen requires a recognized swap or trade event plus USDC, WETH, DIEM, USDT or cbBTC reaching the recipient in the same transaction. 769,929 VVV met that screen with USDC present. A complex transaction can have multiple legs. An asset return does not prove a cash exit, and a missing match can reflect native ETH or another receiver.

[USDC example](https://basescan.org/tx/0x6009eda1f72ffee9cd6d3d6fe9a339ca7e7914dadbed70d40992280639b2d885) · [DIEM example](https://basescan.org/tx/0x8b25d4e755f16e7c3d54ec01e4ad7deeff859436643cda234c165bf1da96dc08) · [Coinbase deposit](https://basescan.org/tx/0xedcc975327be555755c146007daaeb87b8325a6d8af58f44f9e54847ae906e56)

## A week of vesting sold in one order

We used [the Series A terms](https://x.com/ErikVoorhees/status/2072336129269866925), [the vesting period](https://x.com/ErikVoorhees/status/2072336131610321330) and [the founder’s timing estimate](https://x.com/ErikVoorhees/status/2072336136295289075). Divide the grant and any warrants exercised at the start by 1,095 days. We value each release at the [Dec 17 reference price](https://vvv-token-desk.vercel.app/proofs.html#SUP-1) of $26.25. We model $1.31m of burns per 30 days using the [eight-week average](https://vvv-token-desk.vercel.app/t/BURN-4.html) for Oct 19–Dec 13, 2026. That study valued burned tokens at weekly Coinbase prices. It does not establish a future spending commitment or a standing bid.

To measure the gap, multiply the full release by the share investors sell, then subtract modeled burns. The comparison assumes purchases for burns offset sales dollar for dollar, excludes staking emissions and uses unrounded values. At 60% sold, $2.80m of sales in 30 days exceeds $1.31m of burns by $1.49m. The earlier stress model below adds a separate emission scenario.

I tested a week sold at once with no replenishment. In the high case, 80% on one route is 33,242 VVV. That equals $873k at $26.25 or **$971k at the Dec 22 Coinbase mid of $29.208**. This motivates rounding up to $1m per route. A whole week on a single route is $1.21m at that mid, beyond the proposed floor. A grant-only week is $280k. The 80% share is a stress assumption.

| Same VVV sold at once | Dec 18 Coinbase | Dec 18 Aerodrome | Dec 22 Coinbase | Dec 22 Aerodrome |
|---|---:|---:|---:|---:|
| 5,936 · full exercise, one day | 0.36% | 2.10% | 0.40% | 0.34% |
| 9,589 · grant alone, one week | 0.51% | 3.01% | 0.54% | 0.35% |
| 20,776 · half a full week | 3.31% | 5.62% | 2.25% | 0.41% |
| **33,242 · 80% of a full week** | **7.90%** | **8.56%** | **5.36%** | **0.47%** |

Figures are the simulated average execution discount to each venue’s own starting mid. On Dec 22, Coinbase bids yielded $918,877 gross for the 33,242 VVV case, about $52,057 below the mid mark. The [Aerodrome VVV/WETH pool](https://basescan.org/address/0xdebaebe5b2729f7d62072b2ea40472d78d2c1626) yielded an estimated $966,039 of WETH, about $4,585 below its own mark. On Dec 18 the same pool had just $84,981 inside 2%, compared with $2.52m on Dec 22. In two earlier samples on Dec 17 its depth went from $1.52m to $129k in about six minutes. These snapshots cannot establish typical uptime or the cause of the moves.

The methodology walks [Coinbase level 2 bids](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-book) before account-specific trading fees. For one [Aerodrome Slipstream](https://github.com/aerodrome-finance/slipstream) pool it walks initialized ticks at Base blocks 71,817,296 and 73,749,502. It applies the pool fee read at each block (0.3089% and 0.3052%), held constant during each hypothetical trade. The newer factory differed from the archived quoter list. I used the pool state directly and checked the starting price, active liquidity, WETH balance and 2% depth. This is a model, with no executed orders, gas, WETH conversion costs, external arbitrage, cancellations or replenishment. A smart router could split among pools. The CSV flags any quantity remaining at the DEX model’s 20% limit.

For market-wide depth, I summed resting bids or quote assets paid out down to 2% below each venue’s own mid, before fees, using Coinbase, Kraken, Bybit, OKX, Gate and Upbit, and 15 Base pools against stablecoins, WETH or cbBTC. No futures or DIEM pools. The earlier **$5.38m within 20%** combined $2.13m of spot books and $3.25m on Base on Dec 18. Three spot feeds truncated at that width. The tighter 2% band had complete coverage and only $1.53m then.

## Get separate quotes and measure how fast bids return

1. **Q1 · Verify the routes.** Confirm the grant, exercise schedule and custody arrangements with Finance. Ask recipients which venues they can actually access. Sample each venue’s depth every five minutes and measure recovery 1, 5 and 30 minutes after observed sales. Track deposits, forwarders and confirmed swaps separately.
2. **Q2 · Request two prices.** Extend the [earlier playbook](https://vvv-token-desk.vercel.app/playbook-2027.html#s4) with a separately priced Coinbase commitment and a Base commitment resilient to the biggest pool thinning out. Compare fixed retainers for topping up only the persistent shortfall. Test 95% uptime on each route independently and at least 75% of each target on days down more than 5%. Reject double-counting across venues. Price a smaller grant-only case before committing.
3. **Q3 · Adjust to evidence.** Recalculate weekly using actual exercisable units, observed route volumes and time to refill. If Base quotes remain deep across independent pools, prioritize the Coinbase gap. If Base liquidity repeatedly disappears, prioritize an independent second source. For unusually concentrated sales, seek staged execution or block quotes. Do not promise price support.
