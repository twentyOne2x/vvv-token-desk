# VVV Token Desk

Independent research on VVV and DIEM, the two tokens behind Venice AI. It covers how VVV is bought and burned, who can change the contracts, and what happens when large amounts unlock. Each finding comes with a proposed fix and the data behind it.

**Live site: https://vvv-token-desk.vercel.app**

This project isn't affiliated with Venice. It uses public chain and market data.

## Main findings

**1. Venice could burn about 6,300 more VVV a year ($155k) on the same budget.**
The burn bot spends about $4 at a time and pays pool fees on every buy. I simulated grouping its buys from November 22 to December 21, 2026 into $500 orders on CoW Swap, at a 0.86% pool fee. Venice would give up about $100k a year in pool fees and end up about $55k better off, before gas.
*Fix:* group the $4 buys into $500 orders, and test them against the current bot first.
[See the numbers](https://vvv-token-desk.vercel.app/burn-bot.html#constant-fees)

**2. Four signers can instantly upgrade a contract holding 33.3m VVV ($971m).**
Stakers need 7 days to exit, so they couldn't leave before an upgrade takes effect.
*Fix:* delay upgrades by 10 days.
[See the fix](https://vvv-token-desk.vercel.app/fixes.html#b1)

**3. Investors could unlock 178k VVV a month ($5.2m) from July 2027.**
This assumes they exercise every warrant up front. In my simulation, selling $1m at once on Coinbase cost about 7%.
*Fix:* add about $600k of bids on Coinbase and backup liquidity on Base before July.
[See the plan](https://vvv-token-desk.vercel.app/playbook-2027.html#venue-depth)

**4. Venice received 3.29 VVV ($52) less than quoted on a single $100 buy.**
CoW delivered 3.07 VVV against a 6.36 VVV quote, while another solver offered 6.33 VVV.
*Fix:* reject any trade that pays over 1% less than a live quote.
[See the auction](https://vvv-token-desk.vercel.app/burn-bot.html#auction-27691495)

Findings 2 and 3 use a price of $29.18 per VVV, from December 22, 2026. Some pages on the site use an earlier price, shown next to the figure.

## Check it yourself

You need Python 3.10 or later. These run offline from a fresh clone, with nothing to install.

Recompute the $100 buy in finding 4 from the recorded bids and receipts:

```bash
mkdir -p /tmp/vvv-auction
unzip -o research/execution-20261222/VVV-Auction-27691495-evidence.zip -d /tmp/vvv-auction
(cd /tmp/vvv-auction && python3 verify.py)
```

Replay the July 2027 selling scenarios against the saved order books:

```bash
cd research/liquidity-20261222
mkdir -p /tmp/vvv-liquidity
OUT=/tmp/vvv-liquidity python3 matrix.py
OUT=/tmp/vvv-liquidity python3 walk.py
```

## What's in this repo

| Path | What it holds |
|---|---|
| [`research/burn-replay-20261222`](research/burn-replay-20261222) | 30 days of buybacks replayed at each order size and pool fee |
| [`research/execution-20261222`](research/execution-20261222) | CoW Swap fills, the replay inputs and the auction evidence |
| [`research/cow-routing-20261222`](research/cow-routing-20261222) | How VVV reached Venice's wallet across 2,442 fills |
| [`research/safe-fees-20261222`](research/safe-fees-20261222) | What the CoW Swap Safe App fee costs |
| [`research/liquidity-20261222`](research/liquidity-20261222) | Order book and pool depth, and where unlocked VVV went |
| [`research/vesting-market-20261218`](research/vesting-market-20261218) | Vesting history and sale scenarios |
| [`issues.json`](issues.json) | The 28 items on the site's fix list, ranked |
| [`proofs.json`](proofs.json) | The query, source and expected value behind each fact |
| `collector.py`, `refresh_public_data.py` | Live data for the site, republished about every 20 minutes |
| `build_public.py`, `v2_shell.py`, `site/` | The site itself |

## How the numbers are checked

- `proofs.json` holds 1,465 facts, each with its source and expected value. Most can be read again from the chain or a public page. 111 rest on my own analysis files, and the [proofs page](https://vvv-token-desk.vercel.app/proofs.html) shows the source of each one.
- The site won't build if a fact no longer matches its source, or if a sentence changed and hasn't been checked again.
- Simulations are estimates. They can't prove a future fill price, so the fixes start with a small test.

The full site build also needs local analysis files that aren't in this repo. The research folders above work without them.
