"""Publish the dated buyback comparison from the six-day replay output."""
import csv
from pathlib import Path
import shutil
from statistics import median

DATA = Path(__file__).parent / 'research/burn-replay-20261222/six-day.csv'
FILL_BP = 8.721729036831476
ANNUAL = 996252.755001 * 365 / 30  # Matched USDC, 22 Nov–21 Dec 2026.


def comparison(out):
    for name in ('VVV-fee-replay.zip','fee-scenarios.csv','fee-daily.csv'):
        shutil.copyfile(DATA.parent / 'fees' / name, out / 'data' / name)
    for name in ('pilot-costs.csv','smaller.csv','missed-500.csv','missed-1000.csv','VVV-pilot.zip','VVV-pool-claims.zip','VVV-fee-destinations.zip'):
        shutil.copyfile(DATA.parent / 'pilot' / name, out / 'data' / name)
    folder = DATA.parent / 'month'
    for name in ('VVV-month.zip', 'monthly-daily.csv', 'monthly-summary.csv', 'monthly-orders.csv'):
        shutil.copyfile(folder / name, out / 'data' / name)
    with DATA.open() as f:
        rows = list(csv.DictReader(f))

    def case(size, lag, phase):
        sample = [r for r in rows if (int(r['clip']), int(r['lag']), int(r['phase'])) == (size, lag, phase)]
        days = {f'2026-12-{n}' for n in (15, 16, 17, 18, 20, 21)}
        if len(sample) != 6 or {r['day'] for r in sample} != days:
            raise ValueError('Incomplete six-day sample')
        def total(key):
            return sum(float(r[key]) for r in sample)
        usd = total('usd')
        net = total('extra_burn_usd') + total('gas') - total('lp')
        if (round(usd, 2), total('n'), round(total('bot_vvv'), 2)) != (222111.99, 55505, 8357.19) or abs(net-total('net')) > 1e-6:
            raise ValueError('Replay inputs or net accounting changed')
        return dict(extra=total('batch_vvv') - total('bot_vvv'), net=net, annual=net*ANNUAL/usd,
                    wait=sum(float(r['usd'])*float(r['wait_min']) for r in sample)/usd,
                    burn=total('extra_burn_usd')*ANNUAL/usd, gas=total('gas')*ANNUAL/usd, lp=total('lp')*ANNUAL/usd)

    small, large = (case(size, 1, 0) for size in (500, 1000))
    scenarios = [case(1000, 1, p) for p in range(10)]
    typical = median(s['annual'] for s in scenarios)
    low = min(scenarios, key=lambda s: s['annual'])
    before_gas = large['burn'] - large['lp']
    # The Safe App deducts its share from VVV after the other execution costs.
    # Value the withheld tokens at each batch minute, on the full order output.
    charge = ANNUAL * (1 - FILL_BP / 10000) * .001
    with (out / 'data/batch-fee.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['order_usdc', 'first_order_pct', 'lag_minutes', 'annual_budget_usd',
                         'extra_vvv_value_usd', 'lost_lp_usd', 'assumed_gas_savings_usd',
                         'net_without_partner_usd', 'partner_10bp_usd', 'net_with_partner_usd'])
        for size in (500, 1000):
            for phase in range(10):
                sample = case(size, 1, phase)
                amounts = [ANNUAL, sample['burn'], sample['lp'], sample['gas'],
                           sample['annual'], charge, sample['annual'] - charge]
                writer.writerow([size, 100 - phase * 10, 1, *(f'{x:.6f}' for x in amounts)])

    def band(size, fee=0):
        values = [case(size, 1, p)['annual'] - fee for p in range(10)]
        return f"${min(values)/1000:.0f}k–${max(values)/1000:.0f}k"
    if (round(large['extra'], 2), band(1000), round(small['wait'], 1), round(large['wait'], 1)) != (108.22, '$52k–$63k', 10.7, 20.4):
        raise ValueError('Reconcile homepage and replay before publishing')
    (out / 'data/buyback-replay.csv').write_bytes(DATA.read_bytes())
    return f"""
<style>
.replay{{font-variant-numeric:tabular-nums;line-height:1.45;margin:1.4rem 0 2.2rem}}
.replay .eyebrow{{font-size:.76em;letter-spacing:.08em;text-transform:uppercase;font-weight:650;color:#516174}}
.replay h1{{font-size:clamp(1.7rem,4vw,2.4rem);letter-spacing:-.034em;line-height:1.12;margin:10px 0 14px}}
.replay td:not(:first-child){{white-space:nowrap;font-variant-numeric:tabular-nums}}
.replay .regimes td:last-child{{font-weight:650}}
.replay .regimes th,.replay .regimes td{{font-size:clamp(.76rem,2.4vw,.97rem);padding:6px 4px}}
@media(max-width:480px){{#constant-fees .lead{{padding:8px 6px}}.replay .regimes th,.replay .regimes td{{padding:5px 2px;font-size:.73rem}}}}
.replay p{{margin:.75rem 0}}
.replay .summary{{font-size:1.08em;max-width:76ch}}
.replay .pair{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:1.2rem 0 .55rem}}
.replay article{{padding:17px 19px;border:1px solid #cbd4df;border-radius:12px;background:#fff}}
.replay .pilot{{border-color:#27806a;background:#edf8f3}}
.replay h3{{margin:0;font-size:1.15em;letter-spacing:-.025em}}
.replay h3 small{{font-size:.72em;display:block;font-weight:500;letter-spacing:0;margin-bottom:3px}}
.replay dl{{margin:12px 0 0}}
.replay dl div{{display:flex;justify-content:space-between;align-items:baseline;gap:6px;border-top:1px solid #8296a44d;padding:7px 0;font-size:.94em}}
.replay dd{{font-weight:650;margin:0}}
.replay .pilot dd,.replay .pilot h3{{color:#106449}}
.replay .bar{{background:#c9d4db66;border-radius:4px;height:7px;overflow:hidden}}
.replay .bar i{{display:block;background:#607893;height:100%}}
.replay .pilot .bar i{{background:#168366}}
.replay .decision{{border-left:3px solid #168366;padding:.2em 0 .2em .85em;margin:1em 0}}
.replay details{{border-top:1px solid #8296a466;padding:12px 0;font-size:.94em}}
.replay summary{{cursor:pointer;font-weight:650}}
.replay .math{{margin:0}}
.replay .math div{{display:grid;grid-template-columns:1fr auto;gap:12px;align-items:baseline}}
.replay .math div:first-child{{border:0}}
.replay .math dt{{font-size:1em}}
.replay .math dd{{white-space:nowrap}}
.replay .math .subtotal{{font-weight:650;border-top:1px solid currentColor}}
.replay .math .total{{font-weight:700;border-top:2px solid currentColor}}
@media(max-width:670px){{.replay .pair{{gap:7px}}.replay article{{padding:12px 10px}}.replay h3{{font-size:1em}}.replay dl div{{display:block}}.replay dt{{font-size:.82em}}.replay .summary{{font-size:1em}}}}
@media(prefers-color-scheme:dark){{.replay article{{background:#141c25;border-color:#38485b}}.replay .pilot{{background:#0b2622;border-color:#348775}}.replay .pilot dd,.replay .pilot h3{{color:#7ce6c5}}.replay .eyebrow{{color:#acbbca}}.replay .pilot .bar i{{background:#48c7a6}}}}
</style>
<section class="replay" id="replay" aria-labelledby="replay-title">
<div id="constant-fees">
<div class="eyebrow">Nov 22–Dec 21, 2026 UTC · Same 251,773 buys · Three fee scenarios</div>
<h1 id="replay-title">At a 0.86% pool fee, simulated $1,000 batches buy $152k–$156k more VVV to burn each year</h1>
<p class="summary"><b>Test $500 batches first.</b> At 0.86% and equal execution costs, simulated $500 orders bought 517.71 extra VVV versus 520.98 for $1,000 orders, with an average wait of 11.8 versus 22.6 minutes. Set a minimum output and check live fills before scaling.</p>
<p>The bot spends about $4 per trade. It swaps USDC for WETH, then WETH for VVV. On Dec 14 the second pool raised its fee from 0.30% to 0.86%. The first pool still charges 0.30%. We replayed <b>all 30 days</b> under each fee schedule. <a href="#execution-risk">Stress-test the result</a> · <a href="#pool-claims">Follow the WETH</a> · <a href="#safe-fees">Separate Safe App fee</a>.</p>
<p class="decision"><b>At 0.86%, routing around Venice’s pool would give up about $100,054 a year in WETH fees.</b> Venice earns those fees because it supplies liquidity to the pool the bot trades through. The extra VVV the bot could buy would be worth $51,942–$55,462 more per year than the WETH Venice would give up. Saving the full $8,437 in gas would bring that difference to $60,379–$63,899 before new costs.</p>
<div class="lead">
<b>Same 996,252.76 USDC · $1,000 batches · Full first order each day</b>
<div class="tw"><table class="regimes"><thead><tr><th>30 days</th><th>Old<br>0.30%</th><th>Actual<br>Mixed</th><th>Current<br>0.86%</th></tr></thead><tbody>
<tr><td>Bot buys, VVV</td><td>40,149.37</td><td>40,093.89</td><td>39,923.86</td></tr>
<tr><td>CoW buys, VVV</td><td>40,444.84</td><td>40,444.84</td><td>40,444.84</td></tr>
<tr><td>Extra VVV</td><td>295.46</td><td>350.95</td><td>520.98</td></tr>
<tr><th colspan="4">Annualized at the same spending pace</th></tr>
<tr><td>Extra VVV to burn</td><td>$87,987</td><td>$105,784</td><td>$155,516</td></tr>
<tr><td>Pool income given up</td><td>−$34,902</td><td>−$52,181</td><td>−$100,054</td></tr>
<tr><td>Value before gas</td><td>$53,085</td><td>$53,603</td><td>$55,462</td></tr>
<tr><td>Assumed gas savings</td><td>+$8,437</td><td>+$8,437</td><td>+$8,437</td></tr>
<tr><td><b>Net value</b></td><td>$61,521</td><td>$62,040</td><td><b>$63,899</b></td></tr>
<tr><td>Net with 0.10% partner fee</td><td>$49,411</td><td>$49,930</td><td>$51,788</td></tr>
</tbody></table></div>
<p class="nt">Only the bot’s mixed-fee result is observed. The CoW comparison uses 26 similar orders and assumes full execution. We value each difference at settlement before rounding. Only gas could reduce cash spending. New expenses would lower net value.</p></div>
<p>Changing the first order size each day gave a median of <b>$61,753 a year</b> at 0.86%. Without any gas savings, the ten outcomes ranged from <b>$51,942 to $55,462</b>. With full gas savings and the Safe App’s partner fee, they ranged from <b>$48,268 to $51,788</b>.</p>
<p><a href="/buyback-lab.html#current">Run the 0.86% scenario</a> · <a href="#month">Use the actual fees</a> · <a href="/data/fee-scenarios.csv" download>Compare every scenario</a></p>
<details id="fee-data"><summary>Check both swap fees and reproduce all 30 days</summary>
<p>With the second fee fixed at 0.86%, the first pool would charge $2,989 in USDC and the second would charge about $8,526 in WETH over the month. Of that second fee, about $8,224 would accrue to Venice. Both fees already reduce the bot’s output. The comparison also reflects market prices and batching delays.</p>
<p>The historical series includes 186,163 trades at 0.30% and 65,610 at 0.86%. The fee changed in <a href="https://basescan.org/block/70452014">Base block 70,452,014</a>. Two providers confirmed both rates on <a href="https://basescan.org/block/73849048">Dec 22</a>. We reconstructed the previous reserves from each swap’s on-chain balance update and reproduced all 251,773 token amounts exactly with <a href="https://github.com/aerodrome-finance/contracts/blob/main/contracts/Pool.sol">Aerodrome’s pricing formula</a>.</p>
<p>We then repriced each purchase at both fees and recalculated Venice’s share of the fees. Each trade starts at its historical pool balances. This isolates the fee change. It cannot predict how liquidity, trading behavior or future prices would respond. All three scenarios use the same price treatment for Dec 19.</p>
<p><a href="/data/fee-daily.csv" download>Daily results</a> · <a href="/data/VVV-fee-replay.zip" download>Pool data and code</a> · <a href="/data/VVV-month.zip" download>Monthly data</a> · <a href="/data/VVV-replay.zip" download>Original data</a></p>
<p>Extract the pool and monthly ZIPs together beside the unopened original ZIP. Run <code>python3 -I fees.py</code>. Choose size 1000, lag 1, pause 0 and phase 0 to reproduce the table.</p>
</details></div>
<section id="execution-risk" aria-labelledby="risk-title">
<div class="eyebrow">Pilot decision · 0.86% throughout · Same 30 days</div>
<h2 id="risk-title">At $1,000 per order, another $4.29–$4.58 in execution costs would erase the advantage</h2>
<p><b>Test $500 batches against the bot.</b> Use the direct API without the partner fee, set a minimum VVV output from a fresh independent price, and track unspent USDC. Reconcile each order before retrying. Scale only if extra VVV beats foregone pool income and all new costs.</p>
<p>The model assumes CoW delivers 0.087% less VVV than the market benchmark. With no gas savings, the extra tokens cover the lost WETH income until the total shortfall reaches about 0.52%–0.54%. That includes any partner fee. New operating costs lower the threshold.</p>
<div class="tw"><table class="regimes"><thead><tr><th>Annualized · $1,000 orders</th><th>Extra VVV<br>at fill prices</th><th>After lost<br>pool fees</th></tr></thead><tbody>
<tr><td>Original estimate</td><td>$152k–$156k</td><td>+$52k to +$55k</td></tr>
<tr><td>Pay 0.10% partner fee</td><td>$140k–$143k</td><td>+$40k to +$43k</td></tr>
<tr><td>Lose another $2.50 per order</td><td>$122k–$125k</td><td>+$22k to +$25k</td></tr>
<tr><td>Lose another $5 per order</td><td>$91k–$95k</td><td>−$9k to −$5k</td></tr>
</tbody></table></div>
<p class="nt">Each row changes one assumption. All give up about $100k/year in WETH fees. These ten starting sizes assume full execution and no new overhead. No row credits gas savings. The separate $8,437 estimate assumes every dollar of old gas disappears. <a href="/buyback-lab.html#current">Change execution costs and gas</a>.</p>
<p><b>Missed purchases can reverse the token result.</b> Leaving every 50th $1,000 order unfilled through month-end bought 209–335 fewer VVV than the bot and left $18.2k–$21.0k in USDC. The $500 pilot bought 260–316 fewer VVV with $19.3k–$20.5k unspent. We varied which order failed first. These are stress cases with no retry. The USDC remains available.</p>
<details id="pilot-data"><summary>Compare the $500 and $1,000 samples and download the tests</summary>
<p>The original 26 fills of $750–$1,250 came from eight wallets over 18 days. Dropping one wallet at a time moved the 8.72 basis point shortfall to 6.23–10.39 bp. The same 8.72 bp cost was used for both sizes to isolate the wait. Successful fills cannot establish a failure rate.</p>
<p>We also found 50 fills of $375–$625 from 13 wallets over 24 days with no indicated partner fee. One wallet supplied 33. The 14 market orders averaged 1.79 bp below the Coinbase minute close. The other 36 were limit orders. One <a href="https://basescan.org/tx/0xee68e8ac9700d33dccc53fa5e32221cef0dbaef018240e094c8430ac59497847">unusually favorable limit fill</a> pushed the whole sample 16.03 bp above the benchmark. Removing that fill put it 4.57 bp below. Treat the $500 result as a reason to test.</p>
<p>Order kind “sell” here means selling USDC to buy VVV. Prices include timing and venue differences. We stress a thinner market by charging more per order. We do not predict liquidity or how other traders respond.</p>
<p><a href="/data/pilot-costs.csv" download>All cost scenarios</a> · <a href="/data/smaller.csv" download>Smaller fills and order IDs</a> · <a href="/data/missed-500.csv" download>Missed $500 orders</a> · <a href="/data/missed-1000.csv" download>Missed $1,000 orders</a> · <a href="/data/VVV-pilot.zip" download>Methods and code</a></p>
</details>
</section>
<section id="pool-claims" aria-labelledby="claim-title">
<h2 id="claim-title">Venice kept the recent fees in WETH</h2>
<p class="summary">From Nov 22 to Dec 21, the bot’s 251,773 buys earned Venice’s liquidity position an estimated <b>2.863 WETH</b>. By Dec 22, <b>2.416 WETH</b> was still in the pool and <b>0.447 WETH</b> had reached the <a href="https://basescan.org/address/0xb3c89592d84ae6adb6a1aa41515ac14ec822b175">liquidity Safe</a>. The wallet <b>neither transferred nor unwrapped WETH</b> from Nov 22 through <a href="https://basescan.org/block/73733045">Dec 22 at 10:56 UTC</a>.</p>
<p>The 65,610 buys after the fee rose to 0.86% contributed an estimated <b>1.496 WETH</b>. All of it was still unclaimed. These buys are included in the month above.</p>
<p class="decision"><b>The bot could buy more VVV without spending those fees.</b> The $152k–$156k scenario holds the fee at 0.86% and changes the bot’s trading route. It counts only the extra VVV the same USDC could buy. The simulation separately subtracts the WETH income Venice would lose on those trades.</p>
<p><b>Both pools paid the Safe on Dec 1.</b> The <a href="https://basescan.org/tx/0x37d82f7bdb25822ec802546f21d3c0ed3a88d775e4ba38ac32aa95580c7ad35c">VVV/WETH pool paid 26.77 WETH</a> and a <a href="https://basescan.org/tx/0xacc63215a6045d138c4e05d56a27982ccaec26b10bbad5a893200568c59688f8">separate liquidity position paid 23.25 WETH</a>. That raised the wallet balance from 264.22 to 314.24 WETH. These payments include fees from other traders. The bot paid WETH on this leg, so we exclude fees paid in VVV by traders going the other way.</p>
<h3>In July the Safe bought VVV. A burn is unverified.</h3>
<p>Four fee claims from January through July 2026 provided 145.33 WETH, including <a href="https://basescan.org/tx/0x83deba2b647226d31a00d7d41cc7b2933997dcc372a6b5f5bd6720bbb1c8105e">55.50 WETH on July 5</a>. The Safe combined this with <a href="https://basescan.org/tx/0x3ade54a8cbb14a312dc36c274439debe85e299db07d6114fd6e5062f28567fed">121.99 WETH withdrawn from liquidity</a> and bought <b>40,493.41 VVV</b> in 250 CoW trades on July 5–7. The tokens arrived in the Safe alongside 1.5 million VVV it already held.</p>
<p>None of the Safe’s 22 indexed VVV sends from the first purchase through the cutoff went directly to a burn address, the bot or the buyback Safe. The wallet mixed many sources of VVV, so we cannot assign individual sends to the July buys.</p>
<details id="fee-ledger"><summary>Follow the VVV transfers and check the WETH balances</summary>
<p>These figures cover all VVV the wallet sent, regardless of origin. The amounts below count outgoing transfers before any refunds or withdrawals.</p>
<ul>
<li><b>7,900 VVV</b> funded voting incentives. <a href="https://basescan.org/address/0xff34e6c31b9b5323d6a0675ad2b832dc4b4ccb1c#code">Aerodrome</a> received 7,700 across 15 deposits and <a href="https://basescan.org/address/0xe43e4d06d85abfed8bd998c5df2dcfe272c4e8c9#code">Dromos</a> received 200.</li>
<li><b>3,581 VVV</b> went back into <a href="https://basescan.org/tx/0x1a989a6ce8b8d00291f4ab8017511e0669a0414e195775e856cc351825cf9408">Arrakis liquidity</a>. The same transaction returned 8,596 VVV to the Safe, so it gained 5,015 VVV overall.</li>
<li><b>1,423 VVV</b> paid for two December <a href="https://basescan.org/address/0x8bb4c975ff3c250e0ceea271728547f3802b36fd#code">Merkl campaigns</a>, including 42.69 VVV in fees.</li>
<li><b>447 VVV</b> went to <a href="https://basescan.org/tx/0xbb4fe5e41e914152d3012267c050174d0ff46fd61fd3ab22f9427797f2077a33">a wallet holding one VVV</a>. It then <a href="https://basescan.org/tx/0xb63f5576c6936d6bb5d0f1ee9b60ab4b06dbb448135b4d51b4526a41827b3dfb">spent all 448 VVV on a Merkl campaign</a>. Its owner remains unidentified.</li>
</ul>
<p>We also checked outgoing VVV transfers from each of the six recipients from its first receipt in this period through Dec 22 at 10:56 UTC. None went to the zero address, 0x…dead, the burn bot or the buyback Safe. Later hops and the ultimate use of distributed rewards remain unknown.</p>
<p>Venice also reinvested fees. On Sept 4, 2025 the Safe <a href="https://basescan.org/tx/0x30897beecd319aca1c6fbcd4b9f942ce0a660310ce11f984c1c1228e40191ead">claimed 12.68 WETH</a> and <a href="https://basescan.org/tx/0xdd0c3bce7f6e3391dabafcb26f8ba9221ce7a42357fc8d9ea7d06267a3e74645">deposited it into liquidity</a> three minutes later.</p>
<p>We reconciled 15 claims from the VVV/WETH pool against Base receipts since January 2025. The Safe index contained eight. At the cutoff, the pool owed the Safe another 26.51 WETH from all traders, separate from the wallet balance. Two providers returned the same balances. The bot’s contribution is an estimate based on each swap and Venice’s share of pool liquidity.</p>
</details>
<p><a href="/data/VVV-fee-destinations.zip" download>Download the fee ledger, receipts and checks</a> · <a href="/data/VVV-pool-claims.zip" download>Original July and December sample</a></p>
</section>
<div id="month">
<div class="eyebrow">Historical fees · Nov 22–Dec 21, 2026 UTC · 30 complete days</div>
<h2>The 30-day simulation bought 350.95 more VVV at the actual fees</h2>
<p class="summary">The bot spent <b>996,252.76 USDC</b> on 251,773 purchases of roughly $4 each and received <b>40,093.89 VVV</b>. Grouping those purchases into $1,000 CoW orders bought <b>40,444.84 VVV</b> in the simulation. The extra tokens were worth <b>$8,695</b> at the times of purchase.</p>
<p class="decision"><b>At historical fees, try $500 orders.</b> At the same estimated fill cost, they bought 347.68 extra VVV and cut the average wait from 22.6 to 11.8 minutes. Set a minimum VVV output on each order and compare actual fees, fills and retries against the bot.</p>
<h2>Venice could gain about $60k a year in value</h2>
<p>Moving the buys out of Venice’s own pool gives up the fees it earns on those trades. In the full first-batch scenario, the model gained <b>$5,099 over 30 days</b> including $693 of assumed gas savings. Only gas reduces cash spending here. New operating costs would reduce the gain.</p>
<div class="lead"><b>$1,000 orders · No partner fee · Best of ten starting sizes</b>
<dl class="math">
<div><dt>Extra VVV available to burn</dt><dd>+$8,695</dd></div>
<div><dt>Fees Venice would give up</dt><dd>−$4,289</dd></div>
<div class="subtotal"><dt>Value before gas</dt><dd>$4,406</dd></div>
<div><dt>Estimated bot gas assumed avoided</dt><dd>+$693</dd></div>
<div class="total"><dt>30-day net value</dt><dd>$5,099</dd></div>
</dl></div>
<p>Changing the first order size each day gave <b>$58,516–$62,040 a year</b> at this pace. The median was $59,893. Without any gas savings the range fell to <b>$50,079–$53,603</b>. Paying the Safe App’s 0.10% partner fee while avoiding all old gas would leave <b>$46,405–$49,930</b>.</p>
<p><a href="/buyback-lab.html">Change the window, fees and order size</a> · <a href="#month-data">Download the calculations</a></p>
<h2>The fee change explains the $155k estimate</h2>
<p>On Dec 14 the VVV/WETH pool raised its fee from 0.30% to 0.86%. The original study used the six full days with usable Coinbase prices after the increase. It covered Dec 15–18 and 20–21. Dec 19 had a gap.</p>
<p>With the higher fee, rerouting the orders buys more tokens. It also costs Venice more in lost fee income because Venice supplies about 97% of that pool. That’s why the extra VVV changes so much while the net result stays close.</p>
<div class="tw"><table><thead><tr><th>At the same annual budget</th><th>All 30 days</th><th>Dec 15–21</th></tr></thead><tbody>
<tr><td>More VVV to burn</td><td>$105,784</td><td>$155,224</td></tr>
<tr><td>Pool fees forfeited</td><td>−$52,181</td><td>−$100,691</td></tr>
<tr><td>Gas assumed avoided</td><td>+$8,437</td><td>+$8,642</td></tr>
<tr><td><b>Net annual value</b></td><td><b>$62,040</b></td><td><b>$63,175</b></td></tr></tbody></table></div>
<p class="nt">Both columns start each day with a full $1,000 order. Each uses the month’s $12.12m annualized buyback budget. The week is a subset of the month. These figures model execution at historical prices and exclude new expenses.</p>
<details id="month-data"><summary>Check the 30 days, orders and price gap</summary>
<p>The simulation uses the average cost of 26 comparable CoW fills without an indicated partner fee, 8.72 basis points below the market benchmark. It applies the same cost to each batch size. The model assumes full execution one minute after each batch fills. A five-minute delay gave $57,574–$60,707 a year for $1,000 orders.</p>
<p>Coinbase had no VVV price within ten minutes for 972 purchases on Dec 19. Four of 1,011 simulated $1,000 orders used the latest Aerodrome VVV/USDC pool price instead. That price was at most 20 minutes old. Waiting until Coinbase resumed changed the full first-batch estimate from $62,040 to $62,375 a year. WETH/USDC supplied missing ETH prices for pool fees.</p>
<p>We checked the original six days against the archived prices. With refreshed minute prices those same days give 108.28 extra VVV versus the original 108.22. The new calculation also uses historical liquidity shares through Dec 17. One separate $250 transfer lacked a matching purchase.</p>
<p><a download href="/data/monthly-summary.csv">Scenario totals</a> · <a download href="/data/monthly-daily.csv">Daily CSV</a> · <a download href="/data/monthly-orders.csv">Order CSV</a> · <a download href="/data/VVV-month.zip">Monthly inputs and Python replay</a> · <a download href="/data/VVV-replay.zip">Original inputs</a></p>
<p>Extract the monthly ZIP beside the unopened original ZIP. Run <code>python3 replay.py</code>. For the headline, select month, size 1000, lag 1, pause 0 and phase 0.</p>
</details>
</div>
<div class="eyebrow" id="six">Original six days · Dec 15–18 and 20–21 · 2026</div>
<h2>The original six-day simulation gave $52k–$63k a year without a partner fee</h2>
<p><b>Six-day comparison.</b> Submit direct CoW orders without a partner fee. Require a minimum VVV output and measure replacement costs. The model gave up $1.79 over six days to cut the average wait from 20.4 to 10.7 minutes.</p>
<p class="summary">Venice’s bot spent <b>$222,112</b> across 55,505 purchases of about $4 each and received 8,357.19 VVV.
In the best of ten timing scenarios, $1,000 orders priced from comparable CoW fills bought 8,465.41 VVV. That gave Venice <b>108.22 more VVV</b> to burn for the same spend.
The <a href="#100-bill">annual range</a> uses the Nov 22–Dec 21 pace and assumes all <b>$8.6k</b> of estimated bot gas goes away. The estimates exclude new costs. Cash savings are unproven.</p>
<p class="decision"><b>Charging the Safe App’s 0.10% fee on the new $1,000 orders would cut the estimate to {band(1000, charge)} a year.</b> <a href="#batch-fee">Compare the two routes</a>.</p>
<div class="pair">
{_panel(500, small, band(500), large['wait'])}
{_panel(1000, large, band(1000), large['wait'])}
</div>
<p class="nt">Both batch sizes above assume no partner fee. Bars show the average wait per dollar. Each range covers ten different thresholds for the first order of each day. The six-day results above start with a full batch, the best of the ten cases for both sizes.</p>
<p class="decision"><b>Check the pilot against the existing bot.</b> If smaller orders get worse prices, the model can overstate their value. Compare net VVV received, gas, failed orders and time to settlement before scaling.</p>
<h2 id="batch-fee">The Safe App’s 0.10% fee would cost the new batches about $12,100 a year</h2>
<p>The $4 bot trades through Aerodrome. A separate Venice wallet already buys VVV through the CoW Swap Safe App. In all 2,442 fills we checked, the app charged 0.10% of the tokens Venice would otherwise receive. That means about $1 less VVV for every $1,000 spent.</p>
<div class="lead">
<b>Annual gain based on the original six days</b>
<dl class="math">
<div><dt>$1,000 orders without the partner fee</dt><dd>{band(1000)}</dd></div>
<div><dt>$1,000 orders with the fee</dt><dd>{band(1000, charge)}</dd></div>
<div><dt>$500 orders without the partner fee</dt><dd>{band(500)}</dd></div>
<div><dt>$500 orders with the fee</dt><dd>{band(500, charge)}</dd></div>
</dl></div>
<p>We priced the new orders using 26 comparable CoW fills with no indicated partner fee. Their net output already reflects other execution costs. We then deducted 0.10% of the full simulated VVV output, holding prices and timing fixed. At the $12.12m annual spending pace, that reduces the best $1,000 result from <b>${large['annual']:,.0f}</b> to <b>${large['annual'] - charge:,.0f}</b>.</p>
<p>Both cases assume all old bot gas disappears and exclude new costs. The $500 estimate uses prices from larger orders. The <a href="#safe-fees">$6,384–$6,522 estimate for the existing Safe</a> covers a different set of purchases. It is separate from these figures.</p>
<p><a href="/buyback-lab.html#partner">Switch the fee on or off for either period</a> · <a href="/data/batch-fee.csv" download>Compare all 20 scenarios (CSV)</a> · <a href="#cow-routing">Trace the Safe’s fills</a></p>
<h2 id="100-bill">Original six-day high case · $54,187 before gas, $62,782 with assumed gas savings</h2>
<p><a href="#month">See the full 30 days</a>. We valued the 108.22 extra VVV at each batch’s settlement time. They were worth $2,840.45 over six days, or $12.79 for every $1,000 spent. At the same rate on $12.12m of annual purchases, Venice could buy $155,009 more VVV to burn.</p>
<p><b>Most of the cost comes from the first swap, USDC → WETH.</b> The bot then trades WETH for VVV. Venice earns back about 97% of that second pool’s fee. Moving the purchases elsewhere would give up that income. <a href="#swap-legs">See both swaps</a>.</p>
<p>After pool fees, the ten $1,000 scenarios leave <b>${low['burn']-low['lp']:,.0f}–${before_gas:,.0f} per year before gas</b>. Assuming the old gas bill disappears brings the range to <b>{band(1000)}</b> (median ${typical:,.0f}).</p>
<div class="lead">
<b>High case · First order of each day starts at $1,000</b>
<dl class="math">
<div><dt>Extra VVV valued at the time of each trade</dt><dd>+${large['burn']:,.0f}</dd></div>
<div><dt>Pool fees Venice would give up</dt><dd>−${large['lp']:,.0f}</dd></div>
<div class="subtotal"><dt>Value before gas</dt><dd>${before_gas:,.0f}</dd></div>
<div><dt>ETH · estimated bot gas assumed avoided</dt><dd>+${large['gas']:,.0f}</dd></div>
<div class="total"><dt>Annual net value before new costs</dt><dd>${large['annual']:,.0f}</dd></div>
</dl>
</div>
<p><b>Only the gas line represents an expense the model removes.</b> The estimate uses $0.00272 per swap for Dec 15–17 and the mean cost of 120 sampled receipts for the later days. The bot paid gas in ETH. New approvals, failed orders, retries and burns may still cost gas. Deduct any new costs outside the fill price before claiming savings. The net figure already includes the extra VVV. Adding the two would count the tokens twice. The extra tokens count toward burns only if Venice burns them.</p>
<p><a href="/buyback-lab.html#model">Change the batch size, execution cost or annual overhead</a></p>
<p class="nt">The model scales the gain per dollar to $996,252.76 of purchases over Nov 22–Dec 21, or $12.12m a year. Operating costs are excluded. The range varies only the first order size each day. Changing both route and order size means this cannot isolate the effect of batching alone. Live results can fall outside it.</p>
<h2 id="swap-legs">The first swap accounts for $62,909 a year and the second for $4,909 after fees earned back</h2>
<p>Across 55,505 purchases on six days, the first swap fell <b>$1,152.77</b> short of the Coinbase benchmark. The second fell <b>$1,937.47</b> short. Venice’s estimated share of the second pool’s fees offsets <b>$1,847.51</b>, leaving <b>$89.96</b> on that swap.</p>
<p>The table scales those gaps to the Nov 22–Dec 21 spending pace. Each line uses the same $12.12m annual buyback budget. The price gaps include differences between pool prices and Coinbase minute closes.</p>
<div class="lead">
<b>Both swaps · Annualized at the observed pace</b>
<dl class="math">
<div><dt>USDC → WETH · first swap</dt><dd>$62,909</dd></div>
<div><dt>WETH → VVV · second swap before fee income</dt><dd>$105,731</dd></div>
<div><dt>Venice’s estimated pool fee income</dt><dd>−$100,822</dd></div>
<div class="subtotal"><dt>Second swap after fee income</dt><dd>$4,909</dd></div>
<div class="total"><dt>Both swaps before gas</dt><dd>$67,818</dd></div>
</dl>
</div>
<p><b>The $4,909 includes $2,878 in fees for other liquidity providers and a $2,031 price gap.</b> The pool charged 0.86% of WETH in, worth about $103,700 a year. Venice’s share applies to that fee alone. The price gap depends on the benchmark and can change sign.</p>
<p><b>The modeled alternative also has a cost.</b> In the best $1,000 case, the modeled CoW fills and the change in trade timing reduce the $67,818 by $13,631. That leaves <b>$54,187</b>. Adding the assumed $8,595 gas reduction gives <b>$62,782</b> before new costs. This is the same result as the extra VVV calculation above. The $4,909 is already included.</p>
<details id="leg-method"><summary>Data and calculation for each swap</summary>
<p>For Dec 15–18 and 20–21, 2026 UTC, subtract the value of WETH received from USDC spent. Then subtract the value of VVV received from that same WETH value. We use Coinbase ETH and VVV minute closes and value USDC at $1. These marks cannot guarantee a simultaneous trade.</p>
<p>We matched the first three days by minute, swap count and exact WETH amount, and the last three by transaction hash. Three of 55,508 WETH transfers between the pools fell outside the bot sample. The <a href="https://github.com/aerodrome-finance/contracts/blob/main/contracts/Pool.sol">pool contract</a> distributes fees by liquidity share. We use 97.22% and 97.23% snapshots and credit no first-pool income. The model estimates accrued fees. It does not assume the Safe withdrew them.</p>
<p>The replay values the extra VVV at each batch’s later settlement price. The $13,631 combines the modeled fill shortfall and repricing between the original and batch times. The <a href="https://basescan.org/tx/0xa9387be7bdc74e98e00deabb925bfbedfc5a4f49a278cff1447f4946dbf6dafd">Dec 18 example trade</a> shows both pools.</p>
<p><a href="/data/buyback-legs.csv" download>Daily amounts by swap (CSV)</a> · <a href="/data/VVV-swap-legs.zip" download>Base transfers and calculation (ZIP)</a> · <a href="/data/VVV-replay.zip" download>Replay inputs (ZIP)</a></p>
<p>Extract the transfers and calculation beside the unopened replay ZIP. Run <code>python3 swap_legs.py</code> to regenerate the CSV and print the annual estimates.</p>
</details>
<details id="method"><summary>Check the six days, pricing and timing assumptions</summary>
<p>Dec 15–18 and 20–21, 2026 UTC. Dec 19 lacked complete price data. Each day starts empty. The first order uses 10% to 100% of the target in 10% steps. Later orders use the full target, with a final partial order at day end. Each order settles one minute later. A five-minute delay instead puts the full-start results at ${case(500,5,0)['annual']:,.0f} for $500 and ${case(1000,5,0)['annual']:,.0f} for $1,000 per year.</p>
<p>We held the market path fixed. On 26 other CoW orders of $750–$1,250 with no indicated partner fee, the VVV received fell 8.72 basis points short of the Coinbase fill-minute close on a spend-weighted basis. That benchmark includes price movements within the minute. We used the same shortfall for both sizes. The $500 estimate extrapolates from those larger fills. Coinbase minute closes can lag by up to ten minutes. Each batch’s extra VVV is valued at its own settlement time, so slightly more tokens can still mean slightly less dollar value.</p>
<p>For each day, subtract the bot’s actual VVV from simulated VVV. Add avoided gas and subtract the bot’s contribution to Venice’s pool fees from the value of those extra tokens. Multiply the six-day net by ($996,252.76 × 365 / 30) ÷ $222,111.99. The model assumes full execution, no residual LP rebate and no extra overhead. No orders were placed.</p>
<p><a href="/data/buyback-replay.csv" download>Download the daily results (CSV)</a> · Filter <code>lag</code> to 1 and <code>phase</code> to 0 for the comparison above. Phase 9 starts at 10% of target. The file also includes $200 and $2,000 scenarios.</p>
</details>
</section>
"""


def _panel(size, case, interval, longest):
    pilot = size == 500
    return f"""<article class="{'pilot' if pilot else 'baseline'}">
<h3><small>{'Proposed pilot' if pilot else 'Comparison'}</small>${size:,} batches</h3>
<dl><div><dt>Extra VVV</dt><dd>+{case['extra']:.2f}</dd></div>
<div><dt>Six-day net</dt><dd>${case['net']:,.2f}</dd></div>
<div><dt>Annualized net</dt><dd>{interval}</dd></div>
<div><dt>Mean wait</dt><dd>{case['wait']:.1f} min</dd></div></dl>
<div class="bar" aria-hidden="true"><i style="width:{100*case['wait']/longest:.1f}%"></i></div></article>"""
