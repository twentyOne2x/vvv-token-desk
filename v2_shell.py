"""V2.3 Ultra-Scannable Executive UI shell for VVV Token Desk.

Design rules:
  - Zero paragraphs in the top 4 executive cards: strictly 3 crisp bullet points per card.
  - Zero internal ticket codes (SEC-1, TOK-1, Brief 6) or vanity counts (1,457 proofs, block #) in top cards.
  - No unverified bold savings headline on the burn bot until BB-1..3 full-history replay & LP-netting finish.
  - 4 interactive scenario tabs below the table, including a dedicated "2027 Unlock Liquidity Planner"
    defaulting to 100% unlock sell-through with capital required, venue split, and price-impact band.
"""

FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">
  <rect width="64" height="64" rx="16" fill="#0f1419"/>
  <rect x="2" y="2" width="60" height="60" rx="14" stroke="#ffffff" stroke-opacity="0.14" stroke-width="1.5"/>
  <path d="M14 18L26.5 47H31.8L44.2 18H38.4L29.15 40.3L19.9 18H14Z" fill="#f8fafc"/>
  <path d="M31.5 18L40.5 39.2L49.5 18H44.4L40.5 27.6L36.6 18H31.5Z" fill="#38bdf8" fill-opacity="0.9"/>
  <circle cx="49" cy="46" r="5" fill="#10b981"/>
</svg>
"""

FAVICON_TAG = '<link rel="icon" type="image/svg+xml" href="/favicon.svg"><link rel="shortcut icon" href="/favicon.svg">'

SUBPAGE_DARK_CSS = (
    '<style>'
    '@media (prefers-color-scheme:dark){'
    'body{background:#0b0d10!important;color:#eaeef2!important}'
    'a{color:#58a6ff!important}'
    'th{background:#161b22!important;color:#e6edf3!important}'
    'th,td{border-color:#262c36!important}'
    'code,pre{background:#161b22!important;color:#e6edf3!important;border-color:#262c36!important}'
    '.meta,.lead{background:#13171d!important;border-color:#262c36!important;color:#e6edf3!important}'
    '.nt{color:#9ca3af!important}'
    '.cp,#cpmd{background:#161b22!important;color:#e6edf3!important;border-color:#30363d!important}'
    'h2{border-color:#262c36!important}'
    '}'
    '</style>'
)

HEADER_HTML = """<header class="v2-hdr">
  <a href="#welcome" class="v2-brand"><img src="/favicon.svg" alt="" width="24" height="24"><span>VVV Token Desk</span></a>
  <nav class="v2-nav" aria-label="Primary">
    <a href="#welcome">Executive Brief</a>
    <a href="#issues">Action List</a>
    <a href="#simulators">Liquidity &amp; Simulators</a>
    <a href="#now">Live Data</a>
    <details class="v2-docs"><summary>Docs &#9662;</summary>
      <div class="v2-docs-menu">
        <a href="/memo.html">90-Day Leadership Memo</a>
        <a href="/playbook-2027.html">Q1&ndash;Q3 2027 Unlock Playbook</a>
        <a href="/burn-bot.html">Buyback replay</a>
        <a href="/fixes.html">Engineering Fix Briefs (11)</a>
        <a href="/market.html">Market Structure &amp; Depth</a>
        <a href="/map.html">Stakeholder &amp; Dependency Map</a>
        <a href="/proofs.html">Verification &amp; Proofs</a>
        <a href="/t/">All Analyses</a>
        <a href="/grok.html">X / Social Leads</a>
        <a href="/code/" target="_blank" rel="noopener">Scripts &amp; Collector &#8599;</a>
        <a href="/llms.txt">Agent Index (llms.txt)</a>
      </div>
    </details>
  </nav>
  <div id="status"><span id="dot"></span><span id="stat">loading</span></div>
</header>"""


def build_welcome_top(proofs_count, asof):
    """Crisp 4-card, 3-bullet executive brief right above the compact action list."""
    return f"""
<style>
header.v2-hdr{{padding:10px 44px;gap:16px;backdrop-filter:blur(10px);background:color-mix(in srgb,var(--page) 92%,transparent)}}
.v2-brand{{display:inline-flex;align-items:center;gap:9px;text-decoration:none;color:var(--ink);font-weight:700;font-size:16px;letter-spacing:-.015em;white-space:nowrap}}
.v2-brand img{{border-radius:6px;display:block}}
nav.v2-nav{{display:flex;align-items:center;gap:4px;flex-wrap:wrap}}
nav.v2-nav>a,nav.v2-nav summary{{display:inline-flex;align-items:center;gap:5px;padding:5px 10px;border-radius:8px;font-size:14.5px;font-weight:500;color:var(--ink2);text-decoration:none;cursor:pointer;list-style:none;transition:background .15s,color .15s}}
nav.v2-nav>a:hover,nav.v2-nav summary:hover{{color:var(--ink);background:color-mix(in srgb,var(--ink) 6%,transparent)}}
nav.v2-nav summary::-webkit-details-marker{{display:none}}
.v2-docs{{position:relative}}
.v2-docs-menu{{position:absolute;top:calc(100% + 6px);right:0;min-width:230px;background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:6px;box-shadow:0 12px 32px rgba(0,0,0,.16);z-index:40;display:flex;flex-direction:column;gap:2px}}
.v2-docs-menu a{{padding:7px 10px;border-radius:6px;font-size:14px;color:var(--ink);text-decoration:none;display:block}}
.v2-docs-menu a:hover{{background:color-mix(in srgb,var(--s1) 12%,transparent)}}

.v2-welcome-wrap{{padding:22px 36px 4px;max-width:1380px;margin:0 auto}}
.v2-depth-wrap{{padding:8px 36px 24px;max-width:1380px;margin:0 auto}}
@media(max-width:860px){{header.v2-hdr{{padding:10px 16px}}.v2-welcome-wrap{{padding:12px 16px 2px}}.v2-depth-wrap{{padding:8px 16px 16px}}}}

.v2-welcome{{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:24px 26px 22px}}
.v2-w-top{{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:10px;margin-bottom:4px}}
.v2-welcome h1{{margin:0;font-size:26px;line-height:1.2;letter-spacing:-.025em;font-weight:750;color:var(--ink)}}
.v2-welcome-sub{{margin:6px 0 16px;font-size:15.5px;color:var(--ink);opacity:.88;max-width:920px;line-height:1.5;font-weight:450}}
.v2-stakes{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:0 0 18px}}
@media(max-width:900px){{.v2-stakes{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
.v2-stk{{background:var(--page);border:1px solid var(--border);border-radius:10px;padding:10px 13px}}
.v2-stk b{{display:block;font-size:17px;font-weight:750;color:var(--ink);font-variant-numeric:tabular-nums;line-height:1.2}}
.v2-stk span{{display:block;font-size:12.5px;color:var(--ink2);margin-top:3px;line-height:1.3}}

.v2-outcomes{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px}}
@media(max-width:900px){{.v2-outcomes{{grid-template-columns:1fr}}}}
.v2-oc{{background:var(--page);border:1px solid var(--border);border-radius:12px;padding:16px 18px 16px;display:flex;flex-direction:column;gap:9px;transition:border-color .15s}}
.v2-oc:hover{{border-color:color-mix(in srgb,var(--ink) 24%,var(--border))}}
.v2-oc-head{{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:12.5px;color:var(--ink2);font-weight:550}}
.v2-sev{{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;font-weight:700;letter-spacing:.035em;text-transform:uppercase;padding:3px 9px;border-radius:999px}}
.v2-sev::before{{content:"";width:6px;height:6px;border-radius:50%;background:currentColor;opacity:.9}}
.v2-oc.crit .v2-sev{{background:color-mix(in srgb,#dc3c3d 13%,transparent);color:#dc3c3d}}
@media(prefers-color-scheme:dark){{.v2-oc.crit .v2-sev{{color:#f87171}}}}
.v2-oc.high .v2-sev{{background:color-mix(in srgb,#d97706 14%,transparent);color:#b54708}}
@media(prefers-color-scheme:dark){{.v2-oc.high .v2-sev{{color:#fbbf24}}}}
.v2-oc.plan .v2-sev{{background:color-mix(in srgb,#257de0 14%,transparent);color:#257de0}}
@media(prefers-color-scheme:dark){{.v2-oc.plan .v2-sev{{color:#60a5fa}}}}
.v2-oc.road .v2-sev{{background:color-mix(in srgb,#10b981 14%,transparent);color:#0f9d68}}
@media(prefers-color-scheme:dark){{.v2-oc.road .v2-sev{{color:#34d399}}}}
.v2-oc h3{{margin:0;font-size:16.5px;line-height:1.28;font-weight:700;color:var(--ink);letter-spacing:-.015em}}
.v2-oc ul{{margin:0;padding-left:16px;font-size:14px;line-height:1.48;color:var(--ink2)}}
.v2-oc li{{margin:4px 0}}
.v2-oc li b{{color:var(--ink);font-weight:650}}
.v2-oc-foot{{margin-top:auto;padding-top:8px;display:flex;align-items:center;flex-wrap:wrap;gap:8px}}
.v2-cta{{display:inline-flex;align-items:center;gap:6px;padding:7px 13px;border-radius:8px;font-size:13.5px;font-weight:650;text-decoration:none;background:var(--ink);color:var(--page);border:1px solid var(--ink);transition:opacity .15s,transform .12s}}
.v2-cta:hover{{opacity:.88;text-decoration:none}}
.v2-cta-sec{{display:inline-flex;align-items:center;gap:5px;padding:7px 12px;border-radius:8px;font-size:13.5px;font-weight:600;text-decoration:none;background:var(--surface);color:var(--ink);border:1px solid var(--border);transition:border-color .15s}}
.v2-cta-sec:hover{{border-color:var(--s1);text-decoration:none}}

/* ---- Simulators Below Table ---- */
.v2-block{{margin-top:16px}}
.v2-bhead{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:8px;margin-bottom:10px}}
.v2-bhead h2{{margin:0;font-size:20px;font-weight:680;letter-spacing:-.015em}}
.v2-bhead span{{font-size:13.5px;color:var(--ink2)}}

.v2-simcard{{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:18px 20px}}
.v2-simtabs{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px;border-bottom:1px solid var(--border);padding-bottom:12px}}
.v2-stab{{font:600 13.5px system-ui;padding:6px 12px;border-radius:8px;border:1px solid var(--border);background:var(--page);color:var(--ink2);cursor:pointer;transition:background .15s,color .15s,border-color .15s}}
.v2-stab:hover{{color:var(--ink);border-color:var(--s1)}}
.v2-stab.on{{background:var(--ink);color:var(--page);border-color:var(--ink)}}
.v2-spane{{display:none}}
.v2-spane.on{{display:grid;grid-template-columns:minmax(290px,350px) minmax(0,1fr);gap:18px;align-items:start}}
@media(max-width:960px){{.v2-spane.on{{grid-template-columns:1fr}}}}
.v2-controls{{background:var(--page);border:1px solid var(--border);border-radius:10px;padding:14px 16px}}
.v2-presets{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin-bottom:12px}}
.v2-pre{{font:600 12px system-ui;padding:6px 8px;border-radius:7px;border:1px solid var(--border);background:var(--surface);color:var(--ink);cursor:pointer;white-space:nowrap;text-align:center;transition:border-color .15s,background .15s}}
.v2-pre:hover{{border-color:var(--s1)}}
.v2-ctl{{margin:11px 0}}
.v2-ctl label{{display:flex;justify-content:space-between;font-size:13.5px;font-weight:600;margin-bottom:4px}}
.v2-ctl label b{{font-variant-numeric:tabular-nums;color:var(--s1)}}
.v2-ctl input[type=range]{{width:100%;accent-color:var(--s1);cursor:pointer}}
.v2-ctl small{{display:block;font-size:12px;color:var(--ink2);margin-top:2px;line-height:1.35}}
.v2-simout-kpis{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-bottom:12px}}
@media(max-width:640px){{.v2-simout-kpis{{grid-template-columns:1fr}}}}
.v2-skpi{{background:var(--page);border:1px solid var(--border);border-radius:10px;padding:11px 13px}}
.v2-skpi .sl{{font-size:11.5px;color:var(--ink2);text-transform:uppercase;letter-spacing:.04em;font-weight:600}}
.v2-skpi .sv{{font-size:19px;font-weight:700;margin:3px 0 2px;font-variant-numeric:tabular-nums}}
.v2-skpi .sn{{font-size:12.5px;color:var(--ink2);line-height:1.35}}
.v2-svghost{{background:var(--page);border:1px solid var(--border);border-radius:10px;padding:13px 15px}}
.v2-simnote{{margin-top:10px;font-size:13px;color:var(--ink2);line-height:1.48}}
.v2-chk{{display:flex;align-items:center;gap:8px;font-size:13.5px;font-weight:500;margin-top:10px;cursor:pointer}}
.v2-pb-strip{{margin-top:14px;background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:16px 20px}}
.v2-pb-head{{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px;margin-bottom:12px}}
.v2-pb-head h3{{margin:0;font-size:16px;font-weight:700;letter-spacing:-.01em}}
.v2-pb-head a{{font-size:13.5px;font-weight:600;color:var(--s1);text-decoration:none}}
.v2-pb-head a:hover{{text-decoration:underline}}
.v2-pb-cols{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}}
@media(max-width:860px){{.v2-pb-cols{{grid-template-columns:1fr}}}}
.v2-pb-col{{background:var(--page);border:1px solid var(--border);border-radius:10px;padding:12px 14px}}
.v2-pb-col .q{{font-size:11.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:var(--s1);margin-bottom:4px}}
.v2-pb-col .t{{font-size:14px;font-weight:650;color:var(--ink);margin-bottom:5px}}
.v2-pb-col p{{margin:0;font-size:13px;line-height:1.45;color:var(--ink2)}}
.v2-pb-col b{{color:var(--ink)}}
</style>

<div class="v2-welcome-wrap" id="welcome">
  <div class="v2-welcome">
    <div class="v2-w-top">
      <h1>Four proposals for VVV and DIEM</h1>
    </div>
    <p class="v2-welcome-sub">Give stakers 10 days’ notice of upgrades, test $500 buyback batches and plan for potential investor sales from July 2027.</p>

    <div class="v2-stakes">
      <div class="v2-stk"><b>$885m held</b><span>Staking contract · Dec 17, 2026 at $26.25/VVV</span></div>
      <div class="v2-stk"><b>~$155k more VVV/yr</b><span>Modeled burn value at a constant 0.86% second swap fee</span></div>
      <div class="v2-stk"><b>$4.67m vs $1.31m</b><span>30 days of vesting vs modeled burns · Full warrant exercise at $26.25/VVV</span></div>
      <div class="v2-stk"><b>90-day rollout</b><span>Hardening, burns &amp; liquidity in order</span></div>
    </div>

    <div class="v2-outcomes">
      <div class="v2-oc crit">
        <div class="v2-oc-head"><span class="v2-sev">1 &middot; Security</span><span>Base · Dec 17, 2026</span></div>
        <h3>An upgrade could take effect before stakers could exit</h3>
        <ul>
          <li><b>Propose a 10-day delay.</b> Remove the single-key bypass first, then require public notice before staking upgrades and DIEM admin changes.</li>
          <li>Four of the treasury Safe’s six keys could approve an immediate upgrade. Stakers had to wait 7 days after requesting a withdrawal.</li>
          <li>The contract held <b>33.7m VVV</b> worth about <b>$885m at $26.25/VVV</b>. That included 32.4m staked VVV, unpaid rewards and pending withdrawals.</li>
        </ul>
        <div class="v2-oc-foot"><a class="v2-cta" href="/fixes.html#b1">Review the proposed 10-day delay &rarr;</a><a class="v2-cta-sec" href="#GRP-1">Details &darr;</a></div>
      </div>

      <div class="v2-oc high">
        <div class="v2-oc-head"><span class="v2-sev">2 &middot; Buybacks</span><span>Nov 22–Dec 21, 2026</span></div>
        <h3>At a 0.86% pool fee, simulated $1,000 batches buy $152k–$156k more VVV to burn each year</h3>
        <ul>
          <li><b>Test $500 batches first.</b> At 0.86% and equal execution costs, they bought 517.71 extra VVV versus 520.98 for $1,000 orders and cut the wait from 22.6 to 11.8 minutes. Set a minimum output. <a href="/burn-bot.html#execution-risk">Check the loss threshold and missed orders</a>.</li>
          <li><a href="/burn-bot.html#constant-fees">At the Dec 22 fee</a>, $1,000 batches could add <b>$60k–$64k a year in net value</b>. Venice would give up about $100k in pool income. This assumes full gas savings, no partner fee and excludes new expenses.</li>
          <li>At the actual mix of fees, the bot spent <b>$996,253</b> on 251,773 buys. Simulated $1,000 CoW orders bought 40,444.84 VVV versus 40,093.89. That gave Venice 350.95 more VVV worth $8,695.</li>
          <li>After giving up $4,289 of pool fees and assuming $693 less gas, Venice gains <b>$5,099 over 30 days</b> in this scenario. Actual cash savings are unknown.</li>
          <li>Changing the first order size gave <b>$58,516–$62,040 a year</b> without a partner fee or <b>$46,405–$49,930</b> with the Safe App’s 0.10% fee, before new costs.</li>
          <li>The <a href="/burn-bot.html#six">original six days</a> after the fee increase gave $52k–$63k without the fee and $40k–$51k with it. Both studies assume full gas savings.</li>
        </ul>
        <div class="v2-oc-foot"><a class="v2-cta" href="/burn-bot.html">Compare $500 and $1,000 batches &rarr;</a><a class="v2-cta-sec" href="/burn-bot.html#batch-fee">Compare partner fees &rarr;</a><a class="v2-cta-sec" href="/burn-bot.html#swap-legs">See costs by swap &rarr;</a><a class="v2-cta-sec" href="/burn-bot.html#cow-routing">Trace 2,442 CoW fills &rarr;</a><a class="v2-cta-sec" href="/burn-bot.html#auction-27691495">Trace the $100 fill for 3.07 VVV &rarr;</a><a class="v2-cta-sec" href="/burn-bot.html#safe-fees">Check the $6.5k/year fee &rarr;</a><a class="v2-cta-sec" href="/buyback-lab.html">Run the simulation &rarr;</a></div>
      </div>

      <div class="v2-oc plan">
        <div class="v2-oc-head"><span class="v2-sev">3 &middot; July 2027 liquidity</span><span>Dec 22 study</span></div>
        <h3>If investors exercise all warrants, selling 28% of each unlock would match the modeled burn budget</h3>
        <ul>
          <li>Series A investors start vesting around July 2027. Their 1.5m VVV grant releases <b>1,370 VVV a day</b>. If they exercise all 5m warrants up front, that rises to <b>5,936 VVV a day</b>.</li>
          <li>At $26.25/VVV, the full schedule releases <b>$156k a day ($4.67m per 30 days)</b>. The model budgets <b>$44k a day ($1.31m per 30 days)</b> for burns. If investors sell it all, other buyers would need to absorb <b>$112k a day ($3.36m per 30 days)</b>.</li>
          <li><b>Ask market makers to maintain $1m in bids within 2% of the market price on Coinbase and another $1m on Base.</b> Get separate quotes before July. Close Coinbase’s <b>$628k shortfall</b> first. Require backup bids on Base and a deadline to replenish both venues after a sale.</li>
          <li>We simulated selling <b>33,242 VVV</b> at once. The average price fell <b>5.36% below mid on Coinbase</b> and <b>0.47% on Aerodrome</b> on Dec 22. Four days earlier, the same sale on Aerodrome averaged 8.56% below mid.</li>
        </ul>
        <div class="v2-oc-foot"><a class="v2-cta" href="/playbook-2027.html#venue-depth">Compare unlocks, burns and bids &rarr;</a><a class="v2-cta-sec" href="/playbook-2027.html#wallet-routes">Trace 38 wallets &rarr;</a><a class="v2-cta-sec" href="#simulators" onclick="window.__openSim&&window.__openSim('unlock')">Simulate &darr;</a></div>
      </div>

      <div class="v2-oc road">
        <div class="v2-oc-head"><span class="v2-sev">4 &middot; 90-Day Plan &middot; Sequence</span><span>Days 1&ndash;90</span></div>
        <h3>Test the changes and prepare liquidity in 90 days</h3>
        <ul>
          <li><b>Days 1&ndash;14:</b> Ship 10-day timelock + Jan&ndash;Mar emission cuts, exact wallet approvals, and 1% burn slippage cap.</li>
          <li><b>Days 15&ndash;45:</b> Test $500 buybacks against the current bot, publish monthly burn-vs-revenue math, and unwind the $7.2m Morpho risk.</li>
          <li><b>Days 46&ndash;90:</b> Sign laddered Spot &amp; DEX market-maker contract (~$2m @ 2%, $5m&ndash;$10m @ 5%&ndash;15%), set up off-market burn crossing, and stream Voyage grants on API usage.</li>
        </ul>
        <div class="v2-oc-foot"><a class="v2-cta" href="/memo.html">Read the 90-day execution plan &rarr;</a></div>
      </div>
    </div>
  </div>
</div>
"""


def build_depth_below():
    """4 interactive scenario models placed cleanly below the action table, defaulting Unlock Planner to 100% sold."""
    return """
<div class="v2-depth-wrap">
  <div class="v2-block" id="simulators">
    <div class="v2-bhead">
      <h2>Market, Liquidity &amp; Unlock Simulators</h2>
      <span>Dec 18 Spot + Base DEX depth (2%/5%/10%/20%: $1.53m / $2.17m / $3.39m / $5.38m) shown separately from Perps ($2.80m @ 2%)</span>
    </div>
    <div class="v2-simcard">
      <div class="v2-simtabs" role="tablist">
        <button type="button" class="v2-stab on" data-sim="unlock">1. 2027 Unlock Liquidity Planner (100% Sold)</button>
        <button type="button" class="v2-stab" data-sim="defl">2. Net-Deflation Crossover</button>
        <button type="button" class="v2-stab" data-sim="liq">3. Morpho Liquidation &amp; Depth Shock</button>
        <button type="button" class="v2-stab" data-sim="diem">4. DIEM Capacity &amp; Mint Curve</button>
      </div>

      <!-- TAB 1 (DEFAULT): Physical Spot+DEX 2027 Unlock Planner (Almgren-Chriss / Kyle) -->
      <div class="v2-spane on" id="sim-unlock">
        <div class="v2-controls">
          <div class="v2-presets">
            <button type="button" class="v2-pre" data-p="u-100">Status Quo 100%</button>
            <button type="button" class="v2-pre" data-p="u-60">60% Sold</button>
            <button type="button" class="v2-pre" data-p="u-play">2027 Playbook</button>
            <button type="button" class="v2-pre" data-p="u-bear">Bear -30%</button>
          </div>
          <div class="v2-ctl">
            <label>Unlocked VVV Sold <b id="u-sell-v">100%</b></label>
            <input id="u-sell" type="range" min="0" max="100" step="5" value="100">
            <small>Grant alone releases 1,370 VVV/day. The model adds 4,566/day while price exceeds $13.965, a 5% buffer above the warrant price. The slider sets the share sold.</small>
          </div>
          <div class="v2-ctl">
            <label>Monthly Burn / OTC Crossing <b id="u-burn-v">$1.31m/mo</b></label>
            <input id="u-burn" type="range" min="0.50" max="5.00" step="0.01" value="1.31">
            <small>The model uses $1.31m per 30 days from the Oct 19–Dec 13, 2026 average. It separately assumes holders sell 25% of 1m annual emissions from March.</small>
          </div>
          <div class="v2-ctl">
            <label>Physical Spot + DEX 2% Depth <b id="u-dep-v">$1.53m</b></label>
            <input id="u-dep" type="range" min="1.53" max="5.00" step="0.01" value="1.53">
            <small>Dec 18 snapshot · $1.53m @ 2% ($5.38m @ 20%), $26.1m/d counted ADV. Perps ($2.80m) excluded.</small>
          </div>
          <div class="v2-ctl">
            <label>Permanent Impact Sensitivity (&gamma;) <b id="u-gam-v">1.65 (Base)</b></label>
            <input id="u-gam" type="range" min="0.8" max="2.2" step="0.05" value="1.65">
            <small>0.8 = strong MM refill · 1.65 = calibrated base · 2.2 = thin-book stress</small>
          </div>
          <label class="v2-chk"><input id="u-bear-ck" type="checkbox"> Bear macro stress (-30%/yr exogenous drift)</label>
          <label class="v2-chk"><input id="u-guard-ck" type="checkbox"> Morpho guardrail executed (unwinds $7.24m cliff)</label>
        </div>
        <div>
          <div class="v2-simout-kpis">
            <div class="v2-skpi"><div class="sl">Net Monthly Sell Gap</div><div class="sv" id="u-gap">&mdash;</div><div class="sn" id="u-gap-n">Unlock + emission sells minus burn</div></div>
            <div class="v2-skpi"><div class="sl">12m / 18m Structural Path</div><div class="sv" id="u-imp">&mdash;</div><div class="sn" id="u-imp-n">Almgren&ndash;Chriss / Kyle on Spot+DEX</div></div>
            <div class="v2-skpi"><div class="sl">Morpho $14.92 Cliff Status</div><div class="sv" id="u-mor">&mdash;</div><div class="sn" id="u-mor-n">$7.24m seize at -44% (Spot+DEX only)</div></div>
          </div>
          <div class="v2-svghost">
            <div style="font-size:13.5px;font-weight:650;margin-bottom:6px">18-Month Physical Spot+DEX Price Path (Jul 2027 &ndash; Jan 2029 · Start $26.25 · Perps Excluded)</div>
            <div id="u-svg"></div>
          </div>
          <div class="v2-simnote" id="u-note"></div>
        </div>
      </div>

      <!-- TAB 2: Net-Deflation Crossover -->
      <div class="v2-spane" id="sim-defl">
        <div class="v2-controls">
          <div class="v2-presets">
            <button type="button" class="v2-pre" data-p="defl-base">Today Baseline</button>
            <button type="button" class="v2-pre" data-p="defl-parity">12.5% Parity</button>
            <button type="button" class="v2-pre" data-p="defl-scale">$400M Scale</button>
          </div>
          <div class="v2-ctl">
            <label>Annualized Revenue Run-Rate <b id="d-rev-v">$200m</b></label>
            <input id="d-rev" type="range" min="80" max="600" step="10" value="200">
            <small>Founder-stated 24 Nov 2026 run-rate: $200m/yr</small>
          </div>
          <div class="v2-ctl">
            <label>Revenue Share to Buy-and-Burn <b id="d-bsh-v">7.9%</b></label>
            <input id="d-bsh" type="range" min="2" max="20" step="0.1" value="7.9">
            <small>The Oct 19–Dec 13, 2026 burn estimate ($1.31m/month, BURN-4) annualizes to $15.72m or 7.9% of $200m.</small>
          </div>
          <div class="v2-ctl">
            <label>VVV Market Price <b id="d-px-v">$26.25</b></label>
            <input id="d-px" type="range" min="10" max="60" step="0.25" value="26.25">
            <small>17 Dec oracle price basis: $26.25</small>
          </div>
          <div class="v2-ctl">
            <label>Post-Mar 2027 Emission Floor <b id="d-em-v">1.0M VVV/yr</b></label>
            <input id="d-em" type="range" min="0" max="2.0" step="0.1" value="1.0">
            <small>Announced schedule: 1.8M (Jan) &rarr; 1.5M (Feb) &rarr; 1.0M (Mar 2027)</small>
          </div>
          <label class="v2-chk"><input id="d-war" type="checkbox" checked> Add all 5m warrant tokens to the 1.5m VVV grant. The grant vests in both scenarios.</label>
        </div>
        <div>
          <div class="v2-simout-kpis">
            <div class="v2-skpi"><div class="sl">Burn / Emission Ratio</div><div class="sv" id="d-cov">&mdash;</div><div class="sn" id="d-cov-n">Post-March 2027 parity</div></div>
            <div class="v2-skpi"><div class="sl">Annual issuance less burns</div><div class="sv" id="d-net">&mdash;</div><div class="sn" id="d-net-n">Minted minus burned</div></div>
            <div class="v2-skpi"><div class="sl">Breakeven Burn Budget</div><div class="sv" id="d-be">&mdash;</div><div class="sn" id="d-be-n">Monthly USD to reach net-zero</div></div>
          </div>
          <div class="v2-svghost">
            <div style="font-size:13.5px;font-weight:650;margin-bottom:6px">Potential change in circulating VVV (Jan 2027 &ndash; Dec 2028)</div>
            <div id="d-svg"></div>
          </div>
          <div class="v2-simnote" id="d-note"></div>
        </div>
      </div>

      <!-- TAB 3: Morpho Liquidation & Depth Shock -->
      <div class="v2-spane" id="sim-liq">
        <div class="v2-controls">
          <div class="v2-presets">
            <button type="button" class="v2-pre" data-p="liq-30">-30% Drawdown</button>
            <button type="button" class="v2-pre" data-p="liq-43">-43% Morpho Trigger</button>
            <button type="button" class="v2-pre" data-p="liq-jul">Jul 2027 + Stress</button>
          </div>
          <div class="v2-ctl">
            <label>VVV Drawdown From $26.25 <b id="l-dd-v">-43% ($14.96)</b></label>
            <input id="l-dd" type="range" min="10" max="55" step="1" value="43">
            <small>Morpho triggers: -30% ($320k), -39% ($16.03), -43% ($14.92)</small>
          </div>
          <div class="v2-ctl">
            <label>Share of July 2027 investor unlocks sold <b id="l-sell-v">100%</b></label>
            <input id="l-sell" type="range" min="0" max="100" step="5" value="100">
            <small>This stress case assumes all warrants were exercised and 5,936 VVV unlock daily.</small>
          </div>
          <div class="v2-ctl">
            <label>7-Day Unstaking Wave <b id="l-unst-v">2.0%</b></label>
            <input id="l-unst" type="range" min="0" max="15" step="0.5" value="2">
            <small>Share of 32.4M staked VVV entering 7-day exit queue</small>
          </div>
          <div class="v2-ctl">
            <label>Standing Treasury Bid Buffer <b id="l-buf-v">$1.5m</b></label>
            <input id="l-buf" type="range" min="0" max="5" step="0.25" value="1.5">
            <small>Optional limit buyback near $14.92&ndash;$16.03</small>
          </div>
        </div>
        <div>
          <div class="v2-simout-kpis">
            <div class="v2-skpi"><div class="sl">Morpho Liquidation Supply</div><div class="sv" id="l-mor">&mdash;</div><div class="sn" id="l-mor-n">Seizable VVV at drawdown</div></div>
            <div class="v2-skpi"><div class="sl">Shock / Physical 20% Depth</div><div class="sv" id="l-rat">&mdash;</div><div class="sn" id="l-rat-n">vs $5.38m Spot+DEX 20% ($1.53m @ 2%)</div></div>
            <div class="v2-skpi"><div class="sl">30-day investor sales vs burns</div><div class="sv" id="l-war">&mdash;</div><div class="sn" id="l-war-n">vs $1.31m modeled burns per 30 days</div></div>
          </div>
          <div class="v2-svghost">
            <div style="font-size:13.5px;font-weight:650;margin-bottom:6px">Forced Liquidation Shock vs Physical Spot + DEX Depth (2% / 5% / 10% / 20%, Perps Separate)</div>
            <div id="l-svg"></div>
          </div>
          <div class="v2-simnote" id="l-note"></div>
        </div>
      </div>

      <!-- TAB 4: DIEM Capacity & Mint Curve -->
      <div class="v2-spane" id="sim-diem">
        <div class="v2-controls">
          <div class="v2-presets">
            <button type="button" class="v2-pre" data-p="diem-now">Current (37.4k / 40k)</button>
            <button type="button" class="v2-pre" data-p="diem-cap">At Target (40k / 40k)</button>
            <button type="button" class="v2-pre" data-p="diem-exp">Expanded (55k / 60k)</button>
          </div>
          <div class="v2-ctl">
            <label>DIEM Target Supply <b id="m-tgt-v">40,000</b></label>
            <input id="m-tgt" type="range" min="38000" max="80000" step="2000" value="40000">
            <small>Current on-chain scale anchor: 40,000 DIEM (BURN-5)</small>
          </div>
          <div class="v2-ctl">
            <label>Circulating DIEM Supply <b id="m-cur-v">37,422</b></label>
            <input id="m-cur" type="range" min="30000" max="75000" step="500" value="37422">
            <small>37,422 minted (30,471 staked) at 17 Dec snapshot</small>
          </div>
          <div class="v2-ctl">
            <label>Active Daily Credit Utilization <b id="m-utl-v">40%</b></label>
            <input id="m-utl" type="range" min="10" max="100" step="5" value="40">
            <small>Share of $1/day per staked DIEM actually called on Venice API</small>
          </div>
          <div class="v2-ctl">
            <label>Inference Cost-to-Serve per $1 Credit <b id="m-cts-v">$0.45</b></label>
            <input id="m-cts" type="range" min="0.15" max="0.85" step="0.05" value="0.45">
            <small>Internal GPU/provider COGS unknown publicly (ECON-5); stress range</small>
          </div>
        </div>
        <div>
          <div class="v2-simout-kpis">
            <div class="v2-skpi"><div class="sl">Locked sVVV per 1 DIEM</div><div class="sv" id="m-lock">&mdash;</div><div class="sn" id="m-lock-n">Collateral at $26.25/VVV</div></div>
            <div class="v2-skpi"><div class="sl">Active Compute Served / Yr</div><div class="sv" id="m-comp">&mdash;</div><div class="sn" id="m-comp-n">Share of $200m stated run-rate</div></div>
            <div class="v2-skpi"><div class="sl">Est. Annual Serve Cost</div><div class="sv" id="m-cost">&mdash;</div><div class="sn" id="m-cost-n">Offset by 20% locked-stake reward</div></div>
          </div>
          <div class="v2-svghost">
            <div style="font-size:13.5px;font-weight:650;margin-bottom:6px">On-Chain DIEM Mint Curve: 90 &times; e<sup>2(S/T)&sup3;</sup> (sVVV Required per New DIEM)</div>
            <div id="m-svg"></div>
          </div>
          <div class="v2-simnote" id="m-note"></div>
        </div>
      </div>
    </div>

    <div class="v2-pb-strip" id="playbook-2027">
      <div class="v2-pb-head">
        <h3>Q1&ndash;Q3 2027 Execution Playbook &mdash; What We Do, Why &amp; What We Could Be Missing</h3>
        <a href="/playbook-2027.html">Read full step-by-step playbook, market-maker contract spec &amp; blind spots &rarr;</a>
      </div>
      <div class="v2-pb-cols">
        <div class="v2-pb-col">
          <div class="q">Q1 2027 &middot; Jan &ndash; Mar</div>
          <div class="t">Batch Burns + Sign Laddered Spot &amp; DEX Market-Maker Contract</div>
          <p><b>Do:</b> Test $500 buybacks with a firm minimum output and contract <b>laddered Spot &amp; DEX buy depth (~$2m within 2%, $5m&ndash;$10m across 5%&ndash;15%)</b> (futures excluded, 75% kept live on sell-off days). <b>Why:</b> Avoids toxic 2% adverse selection on a 129%-vol token while absorbing real unlock waves.</p>
        </div>
        <div class="v2-pb-col">
          <div class="q">Q2 2027 &middot; Apr &ndash; Jun</div>
          <div class="t">Off-Market Burn-to-Unlock Crossing + Morpho Cap</div>
          <p><b>Do:</b> Sign TWAP off-market crossing with Series A holders, unwind/backstop the <b>$7.24m</b> Morpho liquidation risk (0% cascade), and stream Voyage 2 grants on paid API usage. <b>Why:</b> Eliminates lumpy dump air pockets, exchange-deposit panic, and burn slippage.</p>
        </div>
        <div class="v2-pb-col">
          <div class="q">Q3 2027 &middot; Jul &ndash; Sep</div>
          <div class="t">July Go-Live, Parity Ops &amp; Honest Limits</div>
          <p><b>Do:</b> Run monthly off-market crossing + automated 5m Spot/DEX depth checks, keeping net market unlocks &lt;0.25% of Spot/DEX volume. <b>Watch:</b> Empirical model (not Lean-proved) &mdash; legal cliff dates, real CEX impact, and GPU margins calibrate on Day 30.</p>
        </div>
      </div>
    </div>
  </div>
</div>

<script>
(function(){
  document.addEventListener('click', ev => {
    document.querySelectorAll('details.v2-docs[open]').forEach(d => { if(!d.contains(ev.target)) d.open = false; });
  });

  const tabs = document.querySelectorAll('.v2-stab');
  function openSim(id) {
    tabs.forEach(x => x.classList.toggle('on', x.dataset.sim === id));
    document.querySelectorAll('.v2-spane').forEach(p => p.classList.toggle('on', p.id === 'sim-' + id));
    renderAll();
  }
  window.__openSim = openSim;
  tabs.forEach(t => t.addEventListener('click', () => openSim(t.dataset.sim)));

  const fmtUsd = v => (v < 0 ? '-' : '') + '$' + (Math.abs(v) >= 1e9 ? (Math.abs(v)/1e9).toFixed(2)+'b' : Math.abs(v) >= 1e6 ? (Math.abs(v)/1e6).toFixed(2)+'m' : Math.abs(v) >= 1e3 ? (Math.abs(v)/1e3).toFixed(0)+'k' : Math.abs(v).toFixed(0));
  const fmtVvv = v => (v > 0 ? '+' : v < 0 ? '-' : '') + (Math.abs(v) >= 1e6 ? (Math.abs(v)/1e6).toFixed(2)+'M' : Math.abs(v) >= 1e3 ? (Math.abs(v)/1e3).toFixed(0)+'k' : Math.abs(v).toFixed(0)) + ' VVV';

  // ---- TAB 1: Physical Spot+DEX 18-Month Unlock Simulator (Almgren-Chriss / Kyle, Perps Excluded) ----
  function simSpotPath(sellPct, burnMoUsd, depth2Usd, gammaPerm, macroAnn, morphoGuarded) {
    const P0 = 26.25, ADV0 = 26099162, DEPTH2_0 = 1532899, SIGMA = 0.0676, Y_TEMP = 0.70;
    const GRANT_D = 1500000 / 1095, WAR_D = 5000000 / 1095, EM_SELL_D = (1000000 / 365) * 0.25;
    const burnDay = burnMoUsd / 30, depthMult = depth2Usd / DEPTH2_0, dailyMacro = macroAnn / 365;
    const pts = [P0];
    let p = P0, m1 = false, m2 = false, m2Day = null, m2Pre = null, m2Post = null;
    for (let t = 1; t <= 540; t++) {
      const adv = ADV0 * Math.pow(Math.max(p / P0, 0.15), 0.75) * Math.sqrt(depthMult);
      const warOn = p > 13.30 * 1.05 ? 1 : 0;
      const unlockUsd = (GRANT_D + WAR_D * warOn) * sellPct * p;
      const qNet = unlockUsd + (EM_SELL_D * p) - burnDay;
      let rPerm = -gammaPerm * (SIGMA / depthMult) * (qNet / adv);
      rPerm = Math.max(-0.15, Math.min(0.15, rPerm));
      let pNext = p * Math.exp(dailyMacro + rPerm);
      if (!morphoGuarded) {
        if (!m1 && pNext <= 16.031) {
          m1 = true;
          const liq1 = 35211.27 * pNext;
          const sh1 = Math.max(-0.15, -0.45 * Y_TEMP * SIGMA * Math.sqrt(liq1 / (adv * depthMult * 0.5)));
          pNext *= Math.exp(sh1);
        }
        if (!m2 && pNext <= 14.920) {
          m2 = true; m2Day = t; m2Pre = p;
          const liq2 = 447289.55 * pNext;
          const sh2 = Math.max(-0.28, Math.min(-0.04, -0.65 * Y_TEMP * SIGMA * Math.sqrt(liq2 / (adv * depthMult * 0.5))));
          pNext *= Math.exp(sh2); m2Post = pNext;
        }
      }
      p = Math.max(1.0, pNext);
      pts.push(p);
    }
    return { pts, p180: pts[180], p365: pts[365], p540: pts[540], m2Day, m2Pre, m2Post };
  }

  function renderUnlock() {
    const sell  = +document.getElementById('u-sell').value / 100;
    const burn  = +document.getElementById('u-burn').value * 1e6;
    const dep2  = +document.getElementById('u-dep').value * 1e6;
    const gam   = +document.getElementById('u-gam').value;
    const bear  = document.getElementById('u-bear-ck').checked;
    const guard = document.getElementById('u-guard-ck').checked;
    const macro = bear ? -0.30 : 0.0;

    document.getElementById('u-sell-v').textContent = (sell*100).toFixed(0) + '%';
    document.getElementById('u-burn-v').textContent = '$' + (burn/1e6).toFixed(2) + 'm/mo';
    document.getElementById('u-dep-v').textContent  = '$' + (dep2/1e6).toFixed(2) + 'm';
    document.getElementById('u-gam-v').textContent  = gam.toFixed(2) + (gam < 1.1 ? ' (Refill)' : gam > 1.9 ? ' (Thin)' : ' (Base)');

    const unlockMo = 5936 * 30 * sell * 26.25;
    const emSellMo = (1000000 / 12) * 0.25 * 26.25; // ~$0.55m/mo
    const netGapMo = unlockMo + emSellMo - burn;

    const cur = simSpotPath(sell, burn, dep2, gam, macro, guard);
    const loB = simSpotPath(sell, burn, dep2, 0.80, macro, guard);
    const hiB = simSpotPath(sell, burn, dep2, 2.20, macro, guard);
    const refNo = simSpotPath(0.0, 1.31e6, 1532899, gam, 0.0, false);
    const refSq = simSpotPath(1.0, 1.31e6, 1532899, 1.65, 0.0, false);

    const gEl = document.getElementById('u-gap');
    gEl.textContent = netGapMo > 0 ? '+' + fmtUsd(netGapMo) + '/mo' : fmtUsd(netGapMo) + '/mo';
    gEl.style.color = netGapMo > 2.5e6 ? '#dc3c3d' : netGapMo > 0.5e6 ? '#d97706' : '#10b981';
    document.getElementById('u-gap-n').textContent = fmtUsd(unlockMo) + ' unlock + ' + fmtUsd(emSellMo) + ' em. sell − ' + fmtUsd(burn) + ' burn';

    const pct12 = ((cur.p365 / 26.25) - 1) * 100;
    const pct18 = ((cur.p540 / 26.25) - 1) * 100;
    const iEl = document.getElementById('u-imp');
    iEl.textContent = (pct12 >= 0 ? '+' : '') + pct12.toFixed(1) + '% / ' + (pct18 >= 0 ? '+' : '') + pct18.toFixed(1) + '%';
    iEl.style.color = pct18 < -15 ? '#dc3c3d' : pct18 < -6 ? '#d97706' : '#10b981';
    document.getElementById('u-imp-n').textContent = '$' + cur.p365.toFixed(2) + ' (12m) · $' + cur.p540.toFixed(2) + ' (18m; γ band $' + hiB.p540.toFixed(2) + '–$' + loB.p540.toFixed(2) + ')';

    const mEl = document.getElementById('u-mor');
    if (guard) {
      mEl.textContent = 'Guarded (0%)'; mEl.style.color = '#10b981';
      document.getElementById('u-mor-n').textContent = '$7.24m borrower unwound pre-Jul 2027';
    } else if (cur.m2Day) {
      mEl.textContent = 'Hit Day ' + cur.m2Day; mEl.style.color = '#dc3c3d';
      document.getElementById('u-mor-n').textContent = 'Drops $' + cur.m2Pre.toFixed(2) + ' → $' + cur.m2Post.toFixed(2) + ' into thinned Spot+DEX book';
    } else {
      const mProb = Math.min(60, Math.max(49.7, 49.7 + Math.max(0, netGapMo / 3.9e6) * 5.2 * (1532899 / dep2)));
      mEl.textContent = '~' + mProb.toFixed(0) + '% 6m vol odds'; mEl.style.color = mProb > 53 ? '#d97706' : 'var(--ink)';
      document.getElementById('u-mor-n').textContent = '6.76%/d vol alone is 50% 6m odds; guardrail cuts to 0%';
    }

    const W = 580, H = 228, x0 = 44, x1 = W - 18, y0 = 14, y1 = H - 28;
    const loY = 9, hiY = 30;
    const X = d => x0 + (d / 540) * (x1 - x0);
    const Y = v => y1 - ((Math.max(loY, Math.min(hiY, v)) - loY) / (hiY - loY)) * (y1 - y0);
    const step = 6;
    const pathOf = arr => {
      let s = '';
      for (let d = 0; d <= 540; d += step) s += (d ? 'L' : 'M') + X(d).toFixed(1) + ',' + Y(arr[d]).toFixed(1);
      return s;
    };
    let poly = '';
    for (let d = 0; d <= 540; d += step) poly += X(d).toFixed(1) + ',' + Y(loB.pts[d]).toFixed(1) + ' ';
    for (let d = 540; d >= 0; d -= step) poly += X(d).toFixed(1) + ',' + Y(hiB.pts[d]).toFixed(1) + ' ';
    const curCol = pct18 < -15 ? '#ef4444' : pct18 < -6 ? '#f59e0b' : '#10b981';

    const yGrid = [10, 15, 20, 25, 30].map(v =>
      `<line x1="${x0}" x2="${x1}" y1="${Y(v).toFixed(1)}" y2="${Y(v).toFixed(1)}" stroke="var(--border)" stroke-width="1"/>` +
      `<text x="${x0-6}" y="${(Y(v)+4).toFixed(1)}" text-anchor="end" style="font-size:10.5px">$${v}</text>`
    ).join('');
    const xTicks = [[0,'Jul 27'],[180,'Jan 28'],[365,'Jul 28'],[540,'Jan 29']].map(([d,l]) =>
      `<text x="${X(d).toFixed(1)}" y="${H-6}" text-anchor="${d===0?'start':d===540?'end':'middle'}" style="font-size:10.5px">${l}</text>`
    ).join('');
    const m2Mark = cur.m2Day ? `<circle cx="${X(cur.m2Day).toFixed(1)}" cy="${Y(cur.m2Post).toFixed(1)}" r="4.5" fill="#ef4444"/><text x="${(X(cur.m2Day)-10).toFixed(1)}" y="${(Y(cur.m2Post)+14).toFixed(1)}" text-anchor="end" style="font-size:10.5px;fill:#ef4444;font-weight:600;paint-order:stroke;stroke:var(--page);stroke-width:4px">Morpho -$${(cur.m2Pre-cur.m2Post).toFixed(2)} shock (Day ${cur.m2Day})</text>` : '';

    document.getElementById('u-svg').innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto">
      ${yGrid}${xTicks}
      <line x1="${x0}" x2="${x1}" y1="${Y(14.92).toFixed(1)}" y2="${Y(14.92).toFixed(1)}" stroke="#ef4444" stroke-dasharray="4 4" stroke-opacity="0.7"/>
      <text x="${x0+6}" y="${(Y(14.92)-4).toFixed(1)}" style="font-size:10px;fill:#ef4444">Morpho $14.92 (-44% · $6.67m seize)</text>
      <line x1="${x0}" x2="${x1}" y1="${Y(13.30).toFixed(1)}" y2="${Y(13.30).toFixed(1)}" stroke="#38bdf8" stroke-dasharray="3 4" stroke-opacity="0.75"/>
      <text x="${x0+6}" y="${(Y(13.30)+11).toFixed(1)}" style="font-size:10px;fill:#38bdf8">Warrant price $13.30 · model cutoff $13.965</text>
      <polygon points="${poly}" fill="${curCol}" fill-opacity="0.14"/>
      <path d="${pathOf(refNo.pts)}" fill="none" stroke="var(--mute)" stroke-width="1.6" stroke-dasharray="4 4"/>
      <path d="${pathOf(refSq.pts)}" fill="none" stroke="#f97316" stroke-width="1.5" stroke-dasharray="3 3" stroke-opacity="0.65"/>
      <path d="${pathOf(cur.pts)}" fill="none" stroke="${curCol}" stroke-width="2.8"/>
      <circle cx="${X(540).toFixed(1)}" cy="${Y(cur.p540).toFixed(1)}" r="4" fill="${curCol}"/>
      <text x="${(X(540)-8).toFixed(1)}" y="${(Y(cur.p540) + (cur.p540 < 23 ? 18 : -11)).toFixed(1)}" text-anchor="end" class="strong" style="font-size:11.5px;fill:${curCol};paint-order:stroke;stroke:var(--page);stroke-width:4px">Active: $${cur.p540.toFixed(2)} (${pct18>=0?'+':''}${pct18.toFixed(1)}%)</text>
      <text x="${(X(540)-8).toFixed(1)}" y="${(Y(refNo.p540)-7).toFixed(1)}" text-anchor="end" style="font-size:10px;fill:var(--mute);paint-order:stroke;stroke:var(--page);stroke-width:3px">No-unlock: $${refNo.p540.toFixed(2)}</text>
      ${m2Mark}
    </svg>`;
    document.getElementById('u-note').textContent =
      `Strictly Physical Spot CEX + Base DEX (Perps $2.80m @ 2% excluded — perps cannot settle physical unlocks). Calibrated on MS-1 ($1.53m @ 2%, $5.38m @ 20%), MS-9 ($26.10m/d counted ADV), and 2026 Coinbase σ (6.76%/day) using Almgren–Chriss / Kyle permanent impact (shaded γ = 0.8–2.2). Dashed orange = Status Quo 100% sold (-24.1% @ 18m). Empirical scenario tool (not Lean-proved).`;
  }

  function renderDefl() {
    const rev = +document.getElementById('d-rev').value * 1e6;
    const bsh = +document.getElementById('d-bsh').value / 100;
    const px  = +document.getElementById('d-px').value;
    const emF = +document.getElementById('d-em').value * 1e6;
    const incWar = document.getElementById('d-war').checked;

    document.getElementById('d-rev-v').textContent = '$' + (rev/1e6).toFixed(0) + 'm';
    document.getElementById('d-bsh-v').textContent = (bsh*100).toFixed(1) + '%';
    document.getElementById('d-px-v').textContent  = '$' + px.toFixed(2);
    document.getElementById('d-em-v').textContent  = (emF/1e6).toFixed(1) + 'M VVV/yr';

    const burnUsdYr = rev * bsh;
    const burnVvvYr = burnUsdYr / px;
    const cov = emF > 0 ? burnVvvYr / emF : 9.99;
    const netYr = emF - burnVvvYr;
    const beMo = (emF * px) / 12;

    const covEl = document.getElementById('d-cov');
    covEl.textContent = emF === 0 ? 'Deflationary' : (cov * 100).toFixed(0) + '%';
    covEl.style.color = cov >= 1 ? '#10b981' : cov >= 0.7 ? '#d97706' : '#dc3c3d';
    document.getElementById('d-cov-n').textContent = cov >= 1 ? 'Net deflationary post-Mar 2027' : 'Needs +' + ((1 - cov) * emF / 1e3).toFixed(0) + 'k VVV/yr burn for parity';

    const netEl = document.getElementById('d-net');
    netEl.textContent = fmtVvv(netYr);
    netEl.style.color = netYr <= 0 ? '#10b981' : 'var(--ink)';
    document.getElementById('d-net-n').textContent = fmtUsd(burnUsdYr/12) + '/mo burned vs ' + fmtUsd((emF*px)/12) + '/mo emitted';

    document.getElementById('d-be').textContent = fmtUsd(beMo) + ' / mo';
    document.getElementById('d-be-n').textContent = rev > 0 ? ((beMo * 12 / rev) * 100).toFixed(1) + '% of $' + (rev/1e6).toFixed(0) + 'm revenue' : '';

    const investorTokens = 1.5e6 + (incWar ? 5e6 : 0);
    let cumScen = 0, cumAnn = 0;
    const ptsS = [0], ptsA = [0];
    const baseBurnMo = (1.31e6 / px);
    const scenBurnMo = burnVvvYr / 12;
    for (let m = 1; m <= 24; m++) {
      const emAnn = (m === 1 ? 1.8e6 : m === 2 ? 1.5e6 : 1.0e6) / 12;
      const emScn = (m === 1 ? 1.8e6 : m === 2 ? 1.5e6 : emF) / 12;
      // Vesting changes what can circulate independently of minting.
      const vested = m >= 7 ? investorTokens / 36 : 0;
      cumScen += emScn + vested - scenBurnMo;
      cumAnn  += emAnn + vested - baseBurnMo;
      ptsS.push(cumScen);
      ptsA.push(cumAnn);
    }
    const all = ptsS.concat(ptsA, [0]);
    const lo = Math.min(...all), hi = Math.max(...all), span = (hi - lo) || 1;
    const W = 560, H = 175, x0 = 54, x1 = W - 18, y0 = 14, y1 = H - 26;
    const X = i => x0 + (i / 24) * (x1 - x0);
    const Y = v => y1 - ((v - lo) / span) * (y1 - y0);
    const pathOf = arr => arr.map((v, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ',' + Y(v).toFixed(1)).join('');
    const yZero = Y(0);
    document.getElementById('d-svg').innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto">
      <line x1="${x0}" x2="${x1}" y1="${yZero.toFixed(1)}" y2="${yZero.toFixed(1)}" stroke="var(--axis)" stroke-dasharray="4 4"/>
      <text x="${x0-6}" y="${(yZero+4).toFixed(1)}" text-anchor="end" style="font-size:11px">0</text>
      <text x="${x0-6}" y="${(y0+6).toFixed(1)}" text-anchor="end" style="font-size:11px">${fmtVvv(hi).replace(' VVV','')}</text>
      <text x="${x0-6}" y="${(y1).toFixed(1)}" text-anchor="end" style="font-size:11px">${fmtVvv(lo).replace(' VVV','')}</text>
      <path d="${pathOf(ptsA)}" fill="none" stroke="var(--mute)" stroke-width="2" stroke-dasharray="5 4"/>
      <path d="${pathOf(ptsS)}" fill="none" stroke="${cumScen <= 0 ? '#10b981' : '#257de0'}" stroke-width="2.6"/>
      <text x="${X(0)}" y="${H-6}" style="font-size:11px">Jan 27</text>
      <text x="${X(6)}" y="${H-6}" text-anchor="middle" style="font-size:11px">Jul 27 (Series A)</text>
      <text x="${X(12)}" y="${H-6}" text-anchor="middle" style="font-size:11px">Jan 28</text>
      <text x="${X(24)}" y="${H-6}" text-anchor="end" style="font-size:11px">Dec 28</text>
      <circle cx="${X(24)}" cy="${Y(cumScen).toFixed(1)}" r="4" fill="${cumScen <= 0 ? '#10b981' : '#257de0'}"/>
      <text x="${X(24)-6}" y="${(Y(cumScen)-8).toFixed(1)}" text-anchor="end" class="strong" style="font-size:12px">Scenario: ${fmtVvv(cumScen)}</text>
    </svg>`;
    const realYield = ((emF / 32.4e6) - ((emF + investorTokens / 3 - burnVvvYr) / 81.36e6)) * 100;
    document.getElementById('d-note').textContent =
      `From July 2027 through December 2028, ${(investorTokens / 2).toLocaleString('en-US')} VVV vest over 18 of 36 months. ` +
      `Both lines add those tokens to issuance less burns. Vesting alone tells us neither how many tokens are newly minted nor how many investors sell. ` +
      `The dashed line assumes $1.31m in monthly burns and a 1m VVV annual emission floor (${fmtVvv(cumAnn)} over 24 months). ` +
      `After allowing for growth in potential circulating supply during vesting, modeled staker yield is ${realYield >= 0 ? '+' : ''}${realYield.toFixed(1)}% per year.`;
  }

  function renderLiq() {
    const dd   = +document.getElementById('l-dd').value;
    const sell = +document.getElementById('l-sell').value / 100;
    const unst = +document.getElementById('l-unst').value / 100;
    const buf  = +document.getElementById('l-buf').value * 1e6;
    const px0  = 26.25;
    const px1  = px0 * (1 - dd/100);

    document.getElementById('l-dd-v').textContent = `-${dd}% ($${px1.toFixed(2)})`;
    document.getElementById('l-sell-v').textContent = (sell*100).toFixed(0) + '%';
    document.getElementById('l-unst-v').textContent = (unst*100).toFixed(1) + '%';
    document.getElementById('l-buf-v').textContent  = '$' + (buf/1e6).toFixed(2) + 'm';

    let morUsd = 0, morLabel = 'Below liquidation thresholds';
    if (dd >= 43) { morUsd = 7.24e6 + 0.32e6; morLabel = 'Both 0xc99882e7 loans ($14.92 & $16.03, ~482.5k VVV) + -30% cohort ($320k debt)'; }
    else if (dd >= 39) { morUsd = 0.56e6 + 0.32e6; morLabel = 'Smaller 0xc99882e7 loan ($16.03, ~35.2k VVV) + -30% cohort ($320k debt)'; }
    else if (dd >= 30) { morUsd = 0.32e6; morLabel = 'Other Morpho borrowers (-30% cohort, ~$320k loans across 3 markets)'; }

    const unstUsd = (32.4e6 * unst) * px1 * 0.35;
    const war30Usd = (6500000 / 1095 * 30) * sell * px1;
    const netShockUsd = Math.max(0, morUsd + unstUsd - buf);
    const phys20 = 5.38e6;
    const ratio = netShockUsd / phys20;

    document.getElementById('l-mor').textContent = fmtUsd(morUsd);
    document.getElementById('l-mor-n').textContent = morLabel;
    const rEl = document.getElementById('l-rat');
    rEl.textContent = ratio.toFixed(2) + 'x';
    rEl.style.color = ratio > 1.2 ? '#dc3c3d' : ratio > 0.7 ? '#d97706' : '#10b981';
    document.getElementById('l-rat-n').textContent = fmtUsd(netShockUsd) + ' shock vs $5.38m Spot+DEX 20% ($1.53m @ 2%)';
    document.getElementById('l-war').textContent = fmtUsd(war30Usd) + ' / mo';
    document.getElementById('l-war-n').textContent = (war30Usd / 1.31e6).toFixed(2) + '× modeled $1.31m per 30 days';

    const bars = [
      { lbl: 'Spot + Base DEX @ 2%', val: 1.53, col: '#38bdf8' },
      { lbl: 'Spot + Base DEX @ 5%', val: 2.17, col: '#257de0' },
      { lbl: 'Spot + Base DEX @ 10%', val: 3.39, col: '#1d4ed8' },
      { lbl: 'Spot + Base DEX @ 20%', val: 5.38, col: '#10b981' },
      { lbl: 'Perps @ 2% (separate)', val: 2.80, col: '#94a3b8' },
      { lbl: 'Morpho Seizable Collateral', val: morUsd/1e6, col: '#dc3c3d' },
      { lbl: 'Unstake Sell Wave (35% hit)', val: unstUsd/1e6, col: '#f47230' },
      { lbl: 'Treasury Buffer Applied', val: buf/1e6, col: '#8e4ec6' },
    ];
    const maxV = Math.max(6, ...bars.map(b => b.val));
    const W = 560, H = 232, lx = 180, bw = W - lx - 62;
    const rows = bars.map((b, i) => {
      const y = 8 + i * 28, w = Math.max(2, (b.val / maxV) * bw);
      return `<text x="${lx-8}" y="${y+15}" text-anchor="end" style="font-size:12px">${b.lbl}</text>
              <rect x="${lx}" y="${y+2}" width="${w.toFixed(1)}" height="18" rx="4" fill="${b.col}" fill-opacity="0.88"/>
              <text x="${(lx+w+6).toFixed(1)}" y="${y+15}" class="strong" style="font-size:12px">$${b.val.toFixed(2)}m</text>`;
    }).join('');
    document.getElementById('l-svg').innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto">${rows}</svg>`;
    document.getElementById('l-note').textContent =
      `Physical Spot + Base DEX depth (MS-1 median snapshot, perps excluded): $1.53m @ 2%, $2.17m @ 5%, $3.39m @ 10%, $5.38m @ 20% (Base DEX ticks exact; 2–3 spot CEX APIs truncate past 2%). ` +
      `Verified OR-2 one-way push cost to reach $14.92 (-44%): $1.18m–$1.24m on Coinbase alone, $1.61m–$1.77m across 5 core CEX spot books, or $2.27m–$2.37m across 10 counted CEX spot books (+~$2.15m Base DEX pools).`;
  }

  function renderDiem() {
    const tgt = +document.getElementById('m-tgt').value;
    const cur = +document.getElementById('m-cur').value;
    const utl = +document.getElementById('m-utl').value / 100;
    const cts = +document.getElementById('m-cts').value;
    const px  = 26.25;

    document.getElementById('m-tgt-v').textContent = tgt.toLocaleString();
    document.getElementById('m-cur-v').textContent = cur.toLocaleString();
    document.getElementById('m-utl-v').textContent = (utl*100).toFixed(0) + '%';
    document.getElementById('m-cts-v').textContent = '$' + cts.toFixed(2);

    const svvvPerDiem = (c, t) => 90 * Math.exp(2 * Math.pow(c / t, 3));
    const lockSvvv = svvvPerDiem(cur, tgt);
    const lockUsd  = lockSvvv * px;
    const stakedDiem = cur * (30471 / 37422);
    const capYr = stakedDiem * 365;
    const activeYr = capYr * utl;
    const serveCost = activeYr * cts;
    const lockedVvvTotal = cur * 230;
    const treasOffsetUsd = 0.20 * (lockedVvvTotal / 32.4e6) * 1.0e6 * px;

    document.getElementById('m-lock').textContent = Math.round(lockSvvv).toLocaleString() + ' sVVV';
    document.getElementById('m-lock-n').textContent = fmtUsd(lockUsd) + ' collateral vs ~$2,079 secondary';
    document.getElementById('m-comp').textContent = fmtUsd(activeYr) + ' / yr';
    document.getElementById('m-comp-n').textContent = ((activeYr / 200e6)*100).toFixed(1) + '% of $200m stated revenue (cap ' + fmtUsd(capYr) + ')';
    document.getElementById('m-cost').textContent = fmtUsd(serveCost) + ' / yr';
    document.getElementById('m-cost-n').textContent = 'vs ~' + fmtUsd(treasOffsetUsd) + '/yr treasury locked-reward mint (at 1.0M/yr)';

    const W = 560, H = 175, x0 = 54, x1 = W - 18, y0 = 14, y1 = H - 26;
    const xs = [], ys = [];
    for (let r = 0.5; r <= 1.25; r += 0.03) { xs.push(r); ys.push(svvvPerDiem(r * tgt, tgt)); }
    const hiY = Math.max(...ys);
    const X = r => x0 + ((r - 0.5) / 0.75) * (x1 - x0);
    const Y = v => y1 - (v / hiY) * (y1 - y0);
    const d = xs.map((r, i) => (i ? 'L' : 'M') + X(r).toFixed(1) + ',' + Y(ys[i]).toFixed(1)).join('');
    const curR = Math.min(1.25, Math.max(0.5, cur / tgt));
    const xTgt = X(1.0);
    document.getElementById('m-svg').innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto">
      <line x1="${xTgt.toFixed(1)}" x2="${xTgt.toFixed(1)}" y1="${y0}" y2="${y1}" stroke="#f47230" stroke-dasharray="4 4"/>
      <text x="${(xTgt+4).toFixed(1)}" y="${y0+11}" style="font-size:11px;fill:#f47230">100% Target (${tgt.toLocaleString()})</text>
      <text x="${x0-6}" y="${y0+8}" text-anchor="end" style="font-size:11px">${Math.round(hiY)}</text>
      <text x="${x0-6}" y="${y1}" text-anchor="end" style="font-size:11px">0</text>
      <path d="${d}" fill="none" stroke="#8e4ec6" stroke-width="2.5"/>
      <circle cx="${X(curR).toFixed(1)}" cy="${Y(lockSvvv).toFixed(1)}" r="5" fill="#10b981"/>
      <text x="${X(curR).toFixed(1)}" y="${(Y(lockSvvv)-9).toFixed(1)}" text-anchor="middle" class="strong" style="font-size:12px">${Math.round(lockSvvv)} sVVV (${(curR*100).toFixed(0)}%)</text>
      <text x="${X(0.5)}" y="${H-6}" style="font-size:11px">50% target</text>
      <text x="${X(1.0)}" y="${H-6}" text-anchor="middle" style="font-size:11px">100% target</text>
      <text x="${X(1.25)}" y="${H-6}" text-anchor="end" style="font-size:11px">125% target</text>
    </svg>`;
    document.getElementById('m-note').textContent =
      `Exact StakingV2 formula verified in BURN-5 & BURN-7: rate = 90 × exp(2 × (supply / target)³), hitting 665.0 sVVV/DIEM at 100% of target (40,000 is not a hard cap). Baseline: 37,422 DIEM (30,471 staked, 8.6m VVV locked) at 17 Dec snapshot.`;
  }

  function renderAll() { renderUnlock(); renderDefl(); renderLiq(); renderDiem(); }
  ['u-sell','u-burn','u-dep','u-gam','u-bear-ck','u-guard-ck'].forEach(id => document.getElementById(id).addEventListener('input', renderUnlock));
  ['u-bear-ck','u-guard-ck'].forEach(id => document.getElementById(id).addEventListener('change', renderUnlock));
  ['d-rev','d-bsh','d-px','d-em','d-war'].forEach(id => document.getElementById(id).addEventListener('input', renderDefl));
  ['l-dd','l-sell','l-unst','l-buf'].forEach(id => document.getElementById(id).addEventListener('input', renderLiq));
  ['m-tgt','m-cur','m-utl','m-cts'].forEach(id => document.getElementById(id).addEventListener('input', renderDiem));

  const presets = {
    'u-100': () => { document.getElementById('u-sell').value=100; document.getElementById('u-burn').value=1.31; document.getElementById('u-dep').value=1.53; document.getElementById('u-gam').value=1.65; document.getElementById('u-bear-ck').checked=false; document.getElementById('u-guard-ck').checked=false; renderUnlock(); },
    'u-60': () => { document.getElementById('u-sell').value=60; document.getElementById('u-burn').value=1.31; document.getElementById('u-dep').value=1.53; document.getElementById('u-gam').value=1.65; document.getElementById('u-bear-ck').checked=false; document.getElementById('u-guard-ck').checked=false; renderUnlock(); },
    'u-play': () => { document.getElementById('u-sell').value=100; document.getElementById('u-burn').value=3.00; document.getElementById('u-dep').value=3.50; document.getElementById('u-gam').value=1.65; document.getElementById('u-bear-ck').checked=false; document.getElementById('u-guard-ck').checked=true; renderUnlock(); },
    'u-bear': () => { document.getElementById('u-sell').value=100; document.getElementById('u-burn').value=1.31; document.getElementById('u-dep').value=1.53; document.getElementById('u-gam').value=1.65; document.getElementById('u-bear-ck').checked=true; document.getElementById('u-guard-ck').checked=false; renderUnlock(); },
    'defl-base': () => { document.getElementById('d-rev').value=200; document.getElementById('d-bsh').value=7.9; document.getElementById('d-px').value=26.25; document.getElementById('d-em').value=1.0; document.getElementById('d-war').checked=true; renderDefl(); },
    'defl-parity': () => { document.getElementById('d-rev').value=200; document.getElementById('d-bsh').value=12.5; document.getElementById('d-px').value=26.25; document.getElementById('d-em').value=1.0; document.getElementById('d-war').checked=false; renderDefl(); },
    'defl-scale': () => { document.getElementById('d-rev').value=400; document.getElementById('d-bsh').value=10; document.getElementById('d-px').value=30; document.getElementById('d-em').value=0.5; document.getElementById('d-war').checked=true; renderDefl(); },
    'liq-30': () => { document.getElementById('l-dd').value=30; document.getElementById('l-sell').value=100; document.getElementById('l-unst').value=1; document.getElementById('l-buf').value=0; renderLiq(); },
    'liq-43': () => { document.getElementById('l-dd').value=43; document.getElementById('l-sell').value=100; document.getElementById('l-unst').value=2; document.getElementById('l-buf').value=1.5; renderLiq(); },
    'liq-jul': () => { document.getElementById('l-dd').value=45; document.getElementById('l-sell').value=100; document.getElementById('l-unst').value=5; document.getElementById('l-buf').value=2.5; renderLiq(); },
    'diem-now': () => { document.getElementById('m-tgt').value=40000; document.getElementById('m-cur').value=37422; document.getElementById('m-utl').value=40; document.getElementById('m-cts').value=0.45; renderDiem(); },
    'diem-cap': () => { document.getElementById('m-tgt').value=40000; document.getElementById('m-cur').value=40000; document.getElementById('m-utl').value=60; document.getElementById('m-cts').value=0.45; renderDiem(); },
    'diem-exp': () => { document.getElementById('m-tgt').value=60000; document.getElementById('m-cur').value=55000; document.getElementById('m-utl').value=75; document.getElementById('m-cts').value=0.35; renderDiem(); },
  };
  document.querySelectorAll('.v2-pre').forEach(b => b.addEventListener('click', () => presets[b.dataset.p]?.()));
  renderAll();
})();
</script>
"""
