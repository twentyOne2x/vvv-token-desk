# Venice vesting stress replay

Historical FIFO attribution: the evidence table counts VVV input, not amounts received. Named counterassets are archive labels, not independently verified fills. CEX labels indicate routed transfers, not sales.

| cohort | received VVV | DEX-classified | directly labeled CEX | inferred deposit forwards |
|---|---:|---:|---:|---:|
| stream | 7,417,689 | 504,569 (6.80%) | 58,369 | 106,181 |
| direct | 2,860,387 | 642,783 (22.47%) | 0 | 50,979 |

| DEX input by evidence (VVV) | named asset, no archive inference flag | inferred venue/ETH leg | unresolved evidence | USDC-labeled input (across grades) |
|---|---:|---:|---:|---:|
| stream | 454,095 | 41,042 | 9,432 | 454,898 |
| direct | 409,291 | 233,492 | 0 | 328,935 |

12 weeks beginning Dec 21, 2026. Units: VVV. Vesting is released existing stock; all released units are offered in this stress. No sale assumed for separate emissions. Burn multiple: 1 × archived trailing-rate assumption.

| week UTC | unlock offered | emission | economic burn | effective supply change | unlock + effective change |
|---|---:|---:|---:|---:|---:|
| 2026-12-21 | 93,160 | 38,356 | 14,282 | 24,074 | 117,233 |
| 2026-12-28 | 92,763 | 38,356 | 14,282 | 24,074 | 116,837 |
| 2027-01-04 | 92,763 | 35,068 | 14,282 | 20,786 | 113,549 |
| 2027-01-11 | 92,763 | 34,521 | 14,282 | 20,238 | 113,001 |
| 2027-01-18 | 92,763 | 34,521 | 14,282 | 20,238 | 113,001 |
| 2027-01-25 | 39,421 | 34,521 | 14,282 | 20,238 | 59,659 |
| 2027-02-01 | 3,836 | 32,055 | 14,282 | 17,772 | 21,608 |
| 2027-02-08 | 3,836 | 28,767 | 14,282 | 14,485 | 18,320 |
| 2027-02-15 | 3,836 | 28,767 | 14,282 | 14,485 | 18,320 |
| 2027-02-22 | 3,836 | 28,767 | 14,282 | 14,485 | 18,320 |
| 2027-03-01 | 3,929 | 24,658 | 14,282 | 10,375 | 14,304 |
| 2027-03-08 | 3,676 | 19,178 | 14,282 | 4,896 | 8,571 |
| **Total** | 526,582 | 377,534 | 171,390 | 206,145 | 732,726 |

Gross offered is not post-burn or post-mint net, nor proof of actual fills. Effective supply excludes inaccessible sink balances; it is not raw ERC-20 totalSupply. Economic burns need not represent buy orders in that period.

First full week. Each row independently replays one static 2026-12-16 12:41:50 UTC snapshot; a daily portion is an equal seven-day pacing assumption, not live/executable daily liquidity. One Coinbase USD book and one Aerodrome Basic VVV/WETH pool only. DEX cost includes measured pool fee, vs pre-trade no-fee pool spot; CEX uses its own mid and excludes account fees.

| placement | CEX share | VVV to CEX | Coinbase only | VVV to DEX | DEX avg shortfall |
|---|---:|---:|---|---:|---:|
| 1/7 week | 0% | 0 | not applicable | 13,309 | 10.24% |
| 1/7 week | 50% | 6,654 | within 2.0% of mid | 6,654 | 5.78% |
| 1/7 week | 80% | 10,647 | within 2.0% of mid | 2,662 | 2.89% |
| 1/7 week | 100% | 13,309 | exceeds observed 2% band | 0 | n/a |
| week at once | 0% | 0 | not applicable | 93,160 | 42.74% |
| week at once | 50% | 46,580 | exceeds observed 2% band | 46,580 | 27.41% |
| week at once | 80% | 74,528 | exceeds observed 2% band | 18,632 | 13.51% |
| week at once | 100% | 93,160 | exceeds observed 2% band | 0 | n/a |
