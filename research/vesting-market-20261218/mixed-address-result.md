# Mixed lots expand transaction coverage, not address coverage

[Prior registration](mixed-address-protocol.md) was committed at `fb934ec111541bbfe3f2d8dae153c682a997ee63` before applying this new selection to the archived input. [The result](mixed-address-selection.json) is a blinded sampling-frame check, not another price-window observation.

Of 35 mixed stream/other FIFO hashes to this pool, **34 pass** the fixed rules and one falls below 100 VVV gross. The 34 are all attributed to **one** recipient address in the source. It already supplied a previously examined window: **zero new addresses qualify**. We therefore locked no new transaction and read no subsequent quotes. Selecting the other 34 merely to increase the case count would not answer the address-diversity question. One address is not proof of one beneficial owner; this does not exclude other addresses, pools, chains or venues outside this archive.

The counterleg file supplies a return-asset *label* and evidence class, not an amount, so we require one measured label for the whole transaction and never assign a return to the stream slice. A pool reaction cannot be attributed to the streamed portion of a mixed swap on this basis. A census of the remaining pure-stream same-address cases could still answer a different, date-coverage question; a diversity study needs a different prespecified sampling frame and source, not a threshold change made after seeing this negative result.

**Replay (offline, no third-party packages):** from this directory run `python3 mixed_address_frame.py` and compare against `mixed-address-selection.json`; `python3 -m unittest -v test_mixed_address_frame` exercises address deduplication, deterministic time/hash tie breaking, gross/stream separation, ambiguity rejection and byte-identical archive replay. Git must contain the pinned source commit.


For a distinct source of additional addresses, the [separately registered cross-destination frame](cross-destination-frame/README.md) retains six other recipients. Other destination addresses are not evidence of additional swaps in the original pool.
