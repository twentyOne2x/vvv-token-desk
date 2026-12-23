# Other archived destination addresses are a broader frame, not extra cases for the same pool

After the mixed-frame null result, we separately registered these rules on the Mac before replaying the two outcome-blind input tables. Registration SHA-256: `1f66ec2df81e0c05a684370513352e86d41a30fff2cb399c1688f99a0477bdfc`. This was a local prospective checkpoint; the Git commit includes both registration and result.

Of 362 unique transactions with at least one archive-classified stream/DEX row, 136 meet the full pure, single-identity, positive-lot conditions, 119 sum to >=100 VVV and 65 have exactly one measured counterleg entry with a nonempty return label. Nine of those 65 are at the original pool. The other **56** are assigned to four recorded destination addresses and seven recipients, including **six recipients beyond the original two**. These address counts, not owner counts, overlap: 2+7 is not nine unique recipients.

This supports investigating whether the archive contains a broader set of candidate routes, not adding incomparable events to the original pool's refill sample. A destination may be a router, intermediary, or pool. Neither table proves an underlying execution venue, swap, return amount, beneficiary, or sale for fiat. Next, establish destination type and event-level receipts for prespecified cases before interpreting liquidity. No cases or outcomes selected here.

Offline, from the study directory: `python3 cross-destination-frame/replay.py . | diff -u cross-destination-frame/frame.json -`. Inputs are checked against fixed SHA-256 hashes; no network, later states or quotes.
