"""Dedicated /playbook-2027.html page: Q1-Q3 2027 VVV Unlock Playbook, Physical Spot+DEX Math & Blind Spots.

Strictly Physical Spot CEX + Base DEX (Perps excluded from unlock absorption).
Every step follows the logical structure: What we do -> Why (properties) -> What we could be missing.
"""

PLAYBOOK_2027_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Q1–Q3 2027 Unlock Playbook, Market Math &amp; Blind Spots — VVV Token Desk</title>
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<style>
:root{
  --page:#f7f8fa;--surface:#ffffff;--ink:#111827;--ink2:#4b5563;--mute:#6b7280;
  --border:#e5e7eb;--accent:#2563eb;--good:#059669;--warn:#d97706;--crit:#dc2626;
  --code:#f3f4f6;--callout-bg:#f8fafc;--svg-bg:#ffffff;--svg-grid:#e5e7eb;
}
@media(prefers-color-scheme:dark){
  :root{
    --page:#0b0d10;--surface:#13171d;--ink:#eaeef2;--ink2:#9ca3af;--mute:#6b7280;
    --border:#262c36;--accent:#58a6ff;--good:#34d399;--warn:#fbbf24;--crit:#f87171;
    --code:#161b22;--callout-bg:#0f141b;--svg-bg:#0f141b;--svg-grid:#1f2733;
  }
}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.6 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.top-bar{position:sticky;top:0;z-index:20;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 32px;background:color-mix(in srgb,var(--page) 92%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--border)}
.top-bar .brand{display:inline-flex;align-items:center;gap:9px;color:var(--ink);font-weight:700;font-size:15.5px;text-decoration:none}
.top-bar .brand img{border-radius:6px;display:block}
.top-links{display:flex;gap:14px;flex-wrap:wrap;font-size:14px;font-weight:500}
.top-links a{color:var(--ink2)}
.top-links a:hover{color:var(--ink);text-decoration:none}
.wrap{max-width:1080px;margin:0 auto;padding:28px 28px 72px}
@media(max-width:760px){.top-bar{padding:10px 16px}.wrap{padding:18px 16px 56px}}
.hero{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:24px 26px;margin-bottom:22px}
.eyebrow{display:inline-flex;align-items:center;gap:7px;font-size:12px;font-weight:700;letter-spacing:.045em;text-transform:uppercase;color:var(--accent);margin-bottom:8px}
.hero h1{margin:0 0 8px;font-size:26px;line-height:1.22;letter-spacing:-.02em}
.hero .lead{margin:0 0 18px;font-size:15.5px;color:var(--ink2);max-width:860px}
.kpi-row{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
@media(max-width:820px){.kpi-row{grid-template-columns:repeat(2,minmax(0,1fr))}}
.kpi{background:var(--page);border:1px solid var(--border);border-radius:10px;padding:12px 14px}
.kpi .kl{font-size:11.5px;font-weight:650;letter-spacing:.04em;text-transform:uppercase;color:var(--ink2)}
.kpi .kv{font-size:20px;font-weight:750;margin:3px 0 2px;font-variant-numeric:tabular-nums}
.kpi .ks{font-size:12.5px;color:var(--ink2);line-height:1.35}
.toc{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px;padding-top:14px;border-top:1px solid var(--border);font-size:13.5px}
.toc a{padding:4px 10px;border-radius:999px;border:1px solid var(--border);background:var(--page);color:var(--ink2);font-weight:550}
.toc a:hover{color:var(--ink);border-color:var(--accent);text-decoration:none}

section.step{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:22px 24px;margin-bottom:18px}
.step-hdr{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:10px;padding-bottom:10px;border-bottom:1px solid var(--border)}
.step-hdr h2{margin:0;font-size:19px;letter-spacing:-.015em}
.step-num{display:inline-block;font-size:11.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;padding:3px 9px;border-radius:999px;background:color-mix(in srgb,var(--accent) 13%,transparent);color:var(--accent);margin-right:8px;vertical-align:middle}
.step-tag{font-size:13px;color:var(--ink2);font-weight:500}

.logic-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:14px 0}
@media(max-width:860px){.logic-grid{grid-template-columns:1fr}}
.lg-box{background:var(--callout-bg);border:1px solid var(--border);border-radius:10px;padding:13px 15px}
.lg-box h4{margin:0 0 6px;font-size:12.5px;letter-spacing:.04em;text-transform:uppercase;font-weight:750}
.lg-box.do h4{color:var(--accent)}
.lg-box.why h4{color:var(--good)}
.lg-box.miss h4{color:var(--warn)}
.lg-box p,.lg-box ul{margin:0;font-size:13.8px;color:var(--ink2);line-height:1.5}
.lg-box ul{padding-left:16px}
.lg-box li{margin:4px 0}
.lg-box b{color:var(--ink)}

.tw{overflow-x:auto;margin:14px 0}
table{width:100%;border-collapse:collapse;font-size:13.8px}
th,td{padding:9px 11px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}
th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--ink2);background:var(--page);font-weight:650}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr:last-child td{border-bottom:none}

code{background:var(--code);padding:1px 5px;border-radius:5px;font:12.5px ui-monospace,SFMono-Regular,Menlo,monospace}
.eq{background:var(--code);border:1px solid var(--border);border-radius:10px;padding:12px 16px;margin:12px 0;font:13.5px/1.6 ui-monospace,SFMono-Regular,Menlo,monospace;overflow-x:auto}
.chart-box{background:var(--svg-bg);border:1px solid var(--border);border-radius:12px;padding:14px 16px;margin:16px 0}
.chart-title{font-size:14px;font-weight:700;margin:0 0 2px}
.chart-sub{font-size:12.5px;color:var(--ink2);margin:0 0 10px}
.chart-foot{font-size:12px;color:var(--mute);margin:8px 0 0}

.lever{background:var(--page);border:1px solid var(--border);border-radius:12px;padding:16px 18px;margin:12px 0}
.lever-head{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:8px}
.lever-head h3{margin:0;font-size:16px;font-weight:700}
.pill{display:inline-block;font-size:11.5px;font-weight:700;padding:3px 9px;border-radius:999px;letter-spacing:.03em;text-transform:uppercase}
.pill.good{background:color-mix(in srgb,var(--good) 14%,transparent);color:var(--good)}
.pill.warn{background:color-mix(in srgb,var(--warn) 14%,transparent);color:var(--warn)}
.pill.crit{background:color-mix(in srgb,var(--crit) 14%,transparent);color:var(--crit)}
.pill.blue{background:color-mix(in srgb,var(--accent) 14%,transparent);color:var(--accent)}

.callout{background:color-mix(in srgb,var(--warn) 9%,var(--surface));border:1px solid color-mix(in srgb,var(--warn) 35%,var(--border));border-radius:10px;padding:13px 16px;margin:14px 0;font-size:14px}
.callout b{color:var(--ink)}
.hm-grid{display:grid;grid-template-columns:145px repeat(6,minmax(90px,1fr));gap:5px;margin:12px 0;font-size:12px}
.hm-hdr{font-weight:700;text-align:center;color:var(--ink2);padding:4px 2px}
.hm-rowlbl{display:flex;flex-direction:column;justify-content:center;align-items:flex-end;padding-right:8px;font-weight:700}
.hm-rowlbl small{font-weight:400;color:var(--ink2);font-size:11px}
.hm-cell{border-radius:7px;padding:8px 6px;text-align:center;font-family:ui-monospace,Menlo,monospace}
.hm-cell b{display:block;font-size:14px;margin-bottom:2px}
.hm-cell small{font-size:10.5px;opacity:.9}
.hm-r5{background:color-mix(in srgb,#dc2626 24%,var(--surface));border:1px solid color-mix(in srgb,#dc2626 50%,var(--border))}
.hm-r4{background:color-mix(in srgb,#ea580c 22%,var(--surface));border:1px solid color-mix(in srgb,#ea580c 45%,var(--border))}
.hm-r3{background:color-mix(in srgb,#d97706 20%,var(--surface));border:1px solid color-mix(in srgb,#d97706 42%,var(--border))}
.hm-r2{background:color-mix(in srgb,#059669 18%,var(--surface));border:1px solid color-mix(in srgb,#059669 40%,var(--border))}
.hm-r1{background:color-mix(in srgb,#059669 30%,var(--surface));border:1px solid color-mix(in srgb,#059669 60%,var(--border))}
.hm-sq{outline:2px solid var(--crit);outline-offset:-1px}
.hm-pl{outline:2px solid var(--good);outline-offset:-1px}
.tag-mini{display:inline-block;font-size:9px;font-weight:800;padding:1px 5px;border-radius:4px;margin-bottom:2px;font-family:system-ui,sans-serif;letter-spacing:.03em}
.tag-sq{background:var(--crit);color:#fff}
.tag-pl{background:var(--good);color:#052e16}
</style>
</head>
<body>
<header class="top-bar">
  <a class="brand" href="/"><img src="/favicon.svg" alt="" width="24" height="24"><span>VVV Token Desk</span></a>
  <nav class="top-links">
    <a href="/">&larr; Executive Brief</a>
    <a href="/#simulators">Live Simulator</a>
    <a href="/burn-bot.html">Burn-Bot Audit</a>
    <a href="/market.html">Market Structure</a>
    <a href="/memo.html">90-Day Memo</a>
  </nav>
</header>

<div class="wrap">
  <div class="hero">
    <div class="eyebrow">Q1–Q3 2027 Market &amp; Liquidity Playbook · Strictly Physical Spot + Base DEX</div>
    <h1>Stress test for July 2027 · Full warrant exercise and $7.2m of separate Morpho exposure</h1>
    <p class="lead">The stress test assumes investors exercise every warrant up front. It adds potential staking sales and models liquidation shocks separately. The <a href="#venue-depth">Dec 22 study</a> compares the grant alone with full exercise and sets a target for each venue.</p>
    <div class="kpi-row">
      <div class="kpi"><div class="kl">Full exercise at $26.25/VVV</div><div class="kv">$4.67m / 30 days</div><div class="ks">5,936 VVV a day ($156k) vs $44k in modeled burns</div></div>
      <div class="kpi"><div class="kl">Physical Spot+DEX Depth</div><div class="kv">$1.53m @ 2%</div><div class="ks">$5.38m @ 20% · $26.10m/d counted ADV (perps $2.80m excluded)</div></div>
      <div class="kpi"><div class="kl">Status Quo 18m Drag</div><div class="kv" style="color:var(--crit)">-24.1%</div><div class="ks">100% sold, flat market (-17.5% @ 12m; &gamma; band -13% to -30%)</div></div>
      <div class="kpi"><div class="kl">With 2027 Playbook</div><div class="kv" style="color:var(--good)">-4.6%</div><div class="ks">&gt;80% less drag: $3.0m&ndash;$3.5m Spot/DEX contract + $3m/mo off-market burns + Morpho cap</div></div>
    </div>
    <div class="toc">
      <a href="#s1">1. Physical Market Reality</a>
      <a href="#s2">2. 2027 Supply &amp; Cliff Ledger</a>
      <a href="#s3">3. Simulation Math &amp; Status Quo</a>
      <a href="#s4">4. Four-Lever Playbook (vs. MM)</a>
      <a href="#s5">5. Q1–Q3 2027 Calendar</a>
      <a href="#s6">6. Guarantees &amp; Blind Spots</a>
    </div>
  </div>

  <!-- STEP 1 -->
  <section class="step" id="s1">
    <div class="step-hdr">
      <h2><span class="step-num">Step 1</span>Strip Perps &amp; Wash Volume to Measure Real Physical Capacity</h2>
      <span class="step-tag">Sources: MS-1, MS-9, BB-1</span>
    </div>
    <div class="logic-grid">
      <div class="lg-box do">
        <h4>What we do</h4>
        <p>Separate VVV's order books into <b>Physical Spot CEX + Base Dollar DEX</b> vs. <b>Perpetual Futures</b>, and remove all 18 wash-flagged and 13 excluded exchanges from daily volume before running a single equation.</p>
      </div>
      <div class="lg-box why">
        <h4>Why (market properties)</h4>
        <p>Perps are <b>synthetic cash-settled contracts</b>. An investor unlocking physical VVV on Base cannot deposit tokens into Binance/Hyperliquid perps to exit. Even if they hedge short on perps, the arb counterparty must still dump physical VVV on Spot or Base DEX. Perps are <b>65% of headline 2% depth</b> ($2.80m of $4.33m) — bundling them overstates real absorption by <b>2.8&times;</b>.</p>
      </div>
      <div class="lg-box miss">
        <h4>What we could be missing</h4>
        <ul>
          <li><b>CEX API caps:</b> 2–3 Spot CEX APIs truncate resting levels past 2%, so our 5%/10%/20% Spot CEX sums are conservative observed floors (Base DEX tick-walks have <b>0% truncation</b>).</li>
          <li><b>Hidden liquidity:</b> OTC blocks and CEX iceberg bids do not appear on public L2 snapshots.</li>
        </ul>
      </div>
    </div>

    <div class="tw">
      <table>
        <thead>
          <tr><th>Liquidity Metric (3-Snapshot Median, Dec 17–18 2026)</th><th class="num">Spot CEX (Core 6)</th><th class="num">Base Dollar DEX</th><th class="num">Physical Combined (Model Input)</th><th class="num">Perps (Excluded)</th></tr>
        </thead>
        <tbody>
          <tr><td><b>Resting Bid Depth @ 2%</b> (0 truncated)</td><td class="num">$0.76m</td><td class="num">$0.42m</td><td class="num"><b>$1.53m</b> <small style="color:var(--ink2)">($1.13m–$2.51m)</small></td><td class="num" style="color:var(--mute)">$2.80m</td></tr>
          <tr><td><b>Resting Bid Depth @ 5%</b> (2 Spot CEX trunc*)</td><td class="num">$0.96m*</td><td class="num">$0.95m</td><td class="num"><b>$2.17m</b> <small style="color:var(--ink2)">(floor)</small></td><td class="num" style="color:var(--mute)">$3.78m*</td></tr>
          <tr><td><b>Resting Bid Depth @ 10%</b> (2 Spot CEX trunc*)</td><td class="num">$1.22m*</td><td class="num">$1.78m</td><td class="num"><b>$3.39m</b> <small style="color:var(--ink2)">(floor)</small></td><td class="num" style="color:var(--mute)">$4.03m*</td></tr>
          <tr><td><b>Resting Bid Depth @ 20%</b> (3 Spot CEX trunc*)</td><td class="num">$1.83m*</td><td class="num">$3.30m</td><td class="num"><b>$5.38m</b> <small style="color:var(--ink2)">(floor)</small></td><td class="num" style="color:var(--mute)">$4.87m*</td></tr>
          <tr><td><b>Counted Physical 24h Volume (ADV, MS-9)</b></td><td class="num">$16.77m (10 CEX)</td><td class="num">$9.32m (7 DEX)</td><td class="num"><b>$26.10m / day</b></td><td class="num" style="color:var(--mute)">$8.78m flagged/excl.</td></tr>
          <tr><td><b>Empirical Daily Volatility (&sigma;, 244d Coinbase 1m)</b></td><td class="num">6.76% / day</td><td class="num">&mdash;</td><td class="num"><b>6.76% / day</b> (129.2% ann.)</td><td class="num" style="color:var(--mute)">90d: 6.23% · 30d: 7.07%</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- STEP 2 -->
  <section class="step" id="s2">
    <div class="step-hdr">
      <h2><span class="step-num">Step 2</span>Map Every 2027 Supply Flow &amp; Liquidation Cliff on One Sheet</h2>
      <span class="step-tag">Sources: ECON-13, BB-1, OR-2</span>
    </div>
    <div class="logic-grid">
      <div class="lg-box do">
        <h4>What we do</h4>
        <p>Compare the value of tokens investors sell with the burn budget over the same period. Then test a large sale against the bids available at one time. Morpho liquidations create a separate risk.</p>
      </div>
      <div class="lg-box why">
        <h4>Sales above the burn budget</h4>
        <p>With full exercise and 100% of each release sold, other buyers need to absorb <b>$112k per day ($3.36m per 30 days)</b> after modeled burns. Selling 25% of staking emissions raises this to <b>$130k per day ($3.90m per 30 days)</b>. This scenario excludes liquidation shocks.</p>
      </div>
      <div class="lg-box miss">
        <h4>What we could be missing</h4>
        <ul>
          <li>Vesting gives investors the choice to sell. We stress-test selling the full release. Investors can also hold or stake VVV.</li>
          <li><b>Legal schedule specifics:</b> Exact cliff vs. linear dates and cashless-exercise terms require internal Series A legal docs.</li>
          <li><b>Borrower identity:</b> If <code>0xc99882e7</code> is team-managed and already hedged, forced liquidation risk is lower once confirmed internally.</li>
        </ul>
      </div>
    </div>

    <div class="tw">
      <table>
        <thead><tr><th>2027 Structural Flow / Cliff</th><th class="num">VVV Units</th><th class="num">USD @ $26.25</th><th>Mechanics &amp; Conditions</th></tr></thead>
        <tbody>
          <tr><td><b>Series A grant</b> (1.5m VVV)</td><td class="num">1,370 / day</td><td class="num">$1.08m / 30 days</td><td>The grant vests over three years starting around July 2027.</td></tr>
          <tr><td><b>Additional VVV if investors exercise all warrants</b> (5m VVV)</td><td class="num">4,566 / day</td><td class="num">$3.60m / 30 days</td><td>Investors have eight years to pay about $13.30 per VVV. The price simulation pauses warrant sales at or below $13.965 as a modeling assumption.</td></tr>
          <tr><td><b>Post-Mar 2027 Staking Emissions</b> (1.0M/yr, 25% sold)</td><td class="num">685 / day</td><td class="num">$0.54m / mo</td><td>Assumes 75% stays staked; announced cuts: 1.8M Jan &rarr; 1.5M Feb &rarr; 1.0M Mar</td></tr>
          <tr><td><b>Modeled burn budget</b></td><td class="num">−1,663 / day</td><td class="num" style="color:var(--good)">−$1.31m / 30 days</td><td>Based on the Oct 19–Dec 13, 2026 average. Token amounts use $26.25 per VVV.</td></tr>
          <tr><td><b>Sales above burns including assumed staking sales</b></td><td class="num"><b>4,958 / day</b></td><td class="num" style="color:var(--crit)"><b>$3.90m / 30 days</b></td><td>$130k per day if investors sell everything and stakers sell 25% of emissions. Totals use unrounded inputs.</td></tr>
          <tr><td><b>Discrete Morpho Cliff (<code>0xc99882e7</code>)</b></td><td class="num"><b>482,501 VVV</b></td><td class="num" style="color:var(--crit)"><b>$7.24m seize</b></td><td>Triggers at <b>$16.03</b> (-40%, 35.2k VVV) &amp; <b>$14.92</b> (-44%, 447.3k VVV); 5-CEX push cost $1.61m–$1.77m</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- STEP 3 -->
  <section class="step" id="s3">
    <div class="step-hdr">
      <h2><span class="step-num">Step 3</span>How the Simulator Works &amp; What Happens If We Keep Everything As-Is</h2>
      <span class="step-tag">Almgren–Chriss / Kyle (Spot+DEX Only)</span>
    </div>
    <p style="margin-top:0;color:var(--ink2)">The live simulator on the homepage (and the scenarios below) replaces linear 1-line extrapolation with a daily <b>Almgren–Chriss (2001) / Kyle (1985)</b> physical-spot engine calibrated strictly to VVV's 2026 Spot+DEX telemetry:</p>
    <div class="eq">
      Daily reflexive ADV:      ADV_t = $26.10m &times; (P_t / $26.25)^0.75 &times; sqrt(D_2% / $1.53m)<br>
      Permanent flow impact:    &Delta;r_perm,t = -&gamma; &times; (&sigma; / m_D,eff) &times; (Q_net,t / ADV_t)     [&gamma; = 1.65 base; band 0.8–2.2; &sigma; = 6.76%/d]<br>
      Sell-off book thinning:   m_D,eff = 0.50 &times; m_D  on down days &lt; -5% (from MS-2 empirical sell-off halving)<br>
      Morpho shock (&le;$14.92):  &Delta;r_liq  = -0.65 &times; Y &times; &sigma; &times; sqrt(Seized_USD / (ADV_t &times; m_D,eff))   [Y = 0.70]
    </div>

    <div class="logic-grid">
      <div class="lg-box do">
        <h4>What the simulation shows</h4>
        <p>Holding the Dec 18 model inputs fixed (<code>$1.31m/mo</code> burn, <code>$1.53m</code> Spot+DEX 2% depth) under 100% unlock selling drives <b>-17.5% (12m) to -24.1% (18m)</b> of pure structural drag in a flat market — and accelerates a <code>-30%/yr</code> bear drift straight into the <b>$14.92 Morpho liquidation</b> on Day 437 (<code>$14.93 &rarr; $14.32</code> air pocket).</p>
      </div>
      <div class="lg-box why">
        <h4>Non-obvious volatility finding</h4>
        <p>Running <b>2,000 Monte Carlo paths</b> at VVV's real <code>6.76%/day</code> volatility reveals that even with <b>ZERO unlocks</b>, random market swings hit <code>$14.92</code> on <b>49.7% of 6-month paths</b> (69.2% in 18m). Adding 100%-sold unlocks pushes that to <b>54.9% (6m) / 77.6% (18m)</b> — proving Morpho concentration is an <b>immediate risk today</b>, not just July 2027.</p>
      </div>
      <div class="lg-box miss">
        <h4>What this model leaves out</h4>
        <ul>
          <li><b>2026 bull counterexample:</b> In 2026, VVV absorbed ~4.56M team vesting + ~4.09M emissions and rallied because organic demand dominated.</li>
          <li><b>Staker unbond panic:</b> No endogenous 7-day unstake wave is modeled (<code>ECON-13</code>'s <code>MODEL-4</code> tried and failed its staked-VVV backtest).</li>
          <li><b>MS-2 proxy:</b> Historical 0.5&times; sell-off thinning comes from 22 months of Binance perp books, not Coinbase spot L2 history.</li>
        </ul>
      </div>
    </div>

    <div class="tw">
      <table>
        <thead>
          <tr><th>Scenario (Jul 2027 – Dec 2028 · Start $26.25)</th><th class="num">6m Pure-Flow</th><th class="num">12m Pure-Flow</th><th class="num">18m Pure-Flow</th><th class="num">18m MC Median</th><th class="num">6m Morpho Odds</th></tr>
        </thead>
        <tbody>
          <tr><td><b>No Unlock Baseline</b> ($1.31m/mo burn, $1.53m depth)</td><td class="num">$26.76 (+1.9%)</td><td class="num">$27.28 (+3.9%)</td><td class="num">$27.77 (+5.8%)</td><td class="num">$29.25 (+11.4%)</td><td class="num">49.7% <small>(vol alone)</small></td></tr>
          <tr><td><b>Status Quo — 60% Sold</b> ($1.31m/mo, $1.53m depth)</td><td class="num">$24.94 (-5.0%)</td><td class="num">$23.72 (-9.6%)</td><td class="num">$22.67 (-13.6%)</td><td class="num">$23.71 (-9.7%)</td><td class="num">53.2% (+3.5pp)</td></tr>
          <tr><td><b>Status Quo — 100% Sold</b> ($1.31m/mo, $1.53m depth)</td><td class="num" style="color:var(--warn)">$23.81 (-9.3%)</td><td class="num" style="color:var(--crit)">$21.67 (-17.5%)</td><td class="num" style="color:var(--crit)">$19.92 (-24.1%)</td><td class="num" style="color:var(--crit)">$20.75 (-20.9%)</td><td class="num" style="color:var(--crit)">54.9% (+5.2pp)</td></tr>
          <tr><td><b>Bear (-30%/yr macro) + Status Quo 100% Sold</b></td><td class="num" style="color:var(--crit)">$20.63 (-21.4%)</td><td class="num" style="color:var(--crit)">$16.34 (-37.8%)</td><td class="num" style="color:var(--crit)">$13.18 (-49.8%)</td><td class="num">&mdash;</td><td class="num" style="color:var(--crit)">Hits Day 437</td></tr>
          <tr><td><b>2027 Playbook — 100% Sold</b> ($3m/mo burn, $3.5m SLA, guarded)</td><td class="num" style="color:var(--good)"><b>$25.83 (-1.6%)</b></td><td class="num" style="color:var(--good)"><b>$25.41 (-3.2%)</b></td><td class="num" style="color:var(--good)"><b>$25.03 (-4.6%)</b></td><td class="num" style="color:var(--good)"><b>$26.91 (+2.5%)</b></td><td class="num" style="color:var(--good)"><b>0.0% (guarded)</b></td></tr>
        </tbody>
      </table>
    </div>
    <p style="font-size:13px;color:var(--ink2);margin:6px 0 0">&rarr; <a href="/#simulators"><b>Test every slider and preset interactively in the live simulator on the homepage</b></a> (Status Quo 100%, 60% Sold, 2027 Playbook, and Bear -30%).</p>
  </section>

  <!-- STEP 4 -->
  <section class="step" id="s4">
    <div class="step-hdr">
      <h2><span class="step-num">Step 4</span>The 4-Lever Playbook — Why Token Engineering Must Own This, Not the MM</h2>
      <span class="step-tag">Burn Execution · Spot SLA · OTC Crossing · Morpho Guardrail</span>
    </div>
    <div class="callout">
      <b>Why a Market Maker will not solve this for you:</b> A market maker runs a delta-neutral spread business. They will never warehouse $50m/yr of directional unlock supply, they default to quoting <b>perps</b> (capital efficiency + maker rebates), and they pull bids by ~50% on sharp sell-offs (<code>MS-2</code>) unless bound by enforceable SLAs. Only Venice's internal Token Engineer controls the four levers below.
    </div>

    <div class="lever">
      <div class="lever-head"><h3>Lever 1 · Pilot $500 buybacks before scaling burns</h3><span class="pill good">Jan – Q2 2027</span></div>
      <div class="logic-grid" style="margin:6px 0 0">
        <div class="lg-box do"><h4>What to test</h4><p>Compare <b>$500 batches</b> with the bot’s ~$4 swaps. Require a firm minimum output and check fills, delays and fees before scaling. Tie any increase in the burn budget toward $3.0m/month to GPU margins.</p></div>
        <div class="lg-box why"><h4>$500 batches halve the wait in the model</h4><p>The <a href="/burn-bot.html">six-day replay</a> found $1,149 net for $500 batches versus $1,150 for $1,000, with 10.7 versus 20.4 minutes of waiting. Varying the start of the $1,000 batches gave <b>$52k–$63k in annualized net value</b> after subtracting fees Venice earns back from its own pool. This assumes no partner fee. The <a href="/burn-bot.html#batch-fee">Safe App’s 0.10% fee</a> would cut that range to $40k–$51k. In the high case, $155k in extra VVV less $101k in lost pool fees leaves $54.2k. The model then assumes all <a href="/burn-bot.html#100-bill">$8.6k of estimated bot gas</a> disappears. New costs outside the fill price could reduce the gain.</p></div>
        <div class="lg-box miss"><h4>What could go wrong</h4><p>If API revenue slows or leased-GPU costs compress margins, burns may stay near $1.0m–$1.3m/mo — which is why <b>Lever 2 (Spot SLA)</b> must be in place regardless of revenue growth.</p></div>
      </div>
    </div>

    <div class="lever">
      <div class="lever-head"><h3>Lever 2 · Laddered Spot &amp; Base DEX Market-Maker Contract (Retainer Model — Futures Excluded)</h3><span class="pill blue">Feb – Mar 2027</span></div>
      <div class="logic-grid" style="margin:6px 0 0">
        <div class="lg-box do"><h4>What we do</h4><p>Sign a fixed-retainer <b>Market-Maker Contract</b> requiring <b>laddered USD buy depth</b> — modest tight depth (<b>~$2.0m within 2%</b>, up ~30% from $1.53m) paired with deep cushions at <b>5% ($4m&ndash;$6m) and 10%&ndash;15% ($8m&ndash;$10m)</b> across Core Spot exchanges and Base DEX pools — audited every 5 minutes, with <b>futures excluded</b> and <b>75% kept live on &lt;-5% sell-off days</b>.</p></div>
        <div class="lg-box why"><h4>Why laddered (not stuffed at 2%)</h4><p>On a <b>6.76%/day (129% annual vol)</b> token, price crosses &plusmn;2% dozens of times a week. Cramming $3.5m inside &plusmn;2% exposes LPs/MMs to brutal CEX-to-DEX latency arbitrage (LVR &approx; 21%/yr), making retainers prohibitively expensive. Putting ~$2.0m at 2% handles normal retail/burn flow cleanly, while deep 5%&ndash;15% cushions absorb unlock dumps and protect the Morpho cliff at realistic retainer cost.</p></div>
        <div class="lg-box miss"><h4>What could go wrong</h4><p>Market makers prefer <b>Token Loan + Call Option</b> deals (like Wintermute&rsquo;s model, matching <code>TRN-2</code>&rsquo;s unverified 650k VVV gap) which create hidden dilution when VVV rallies. Use a transparent monthly cash retainer ($15k&ndash;$30k/mo) with strict uptime clawbacks instead, and require read-only MM depth feeds past 2% where CEX APIs truncate levels.</p></div>
      </div>
      <div class="tw" style="margin:10px 0 0">
        <table>
          <thead><tr><th>Contract Clause (Plain English)</th><th>Industry Default (Bad for Venice)</th><th>Recommended Venice 2027 Contract</th></tr></thead>
          <tbody>
            <tr><td><b>Commercial Structure</b></td><td>Token Loan + Call Options (zero upfront cash, but creates surprise dilution if VVV rallies; e.g. <code>TRN-2</code>)</td><td><b>Fixed Monthly Cash Retainer</b> (~$15k&ndash;$30k/mo across venues) + zero call options (zero dilution, clean incentives)</td></tr>
            <tr><td><b>Laddered USD Depth Target</b></td><td>Vague &ldquo;liquidity&rdquo; or stuffing depth at &plusmn;2% (high toxic-flow cost) or quoting in VVV units (shrinks when price drops)</td><td><b>USD-denominated ladder:</b> ~$2.0m within 2% (handles routine flow without extreme LVR) + <b>$4m&ndash;$6m @ 5%</b> + <b>$8m&ndash;$10m @ 10%&ndash;15%</b> (catches unlock dumps &amp; Morpho cliff)</td></tr>
            <tr><td><b>Futures / Perps Rule</b></td><td>Perps counted toward total depth (MMs put 65%+ on perps for leverage &amp; rebates)</td><td><b>Futures excluded (0% credit):</b> only real Spot exchanges &amp; Base DEX pools count toward the quota</td></tr>
            <tr><td><b>Uptime &amp; Crash Floor</b></td><td>Unverified self-reporting; MM pulls 50%+ of bids during sell-offs (<code>MS-2</code>)</td><td><b>95%+ time-weighted uptime</b> (5m independent snapshots) + <b>75% depth floor on &lt;-5% down days</b>, enforced via automatic fee clawbacks</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="lever">
      <div class="lever-head"><h3>Lever 3 · Zero-Slippage OTC Burn-to-Unlock Crossing Facility</h3><span class="pill blue">Apr – Jun 2027</span></div>
      <div class="logic-grid" style="margin:6px 0 0">
        <div class="lg-box do"><h4>What we do</h4><p>Sign a standing <b>Treasury Crossing Facility</b> with Series A holders: Venice's monthly buy-and-burn budget buys vested VVV directly off-market at <b>24h/7d CEX TWAP</b> and burns it on-chain in one verifiable monthly transaction.</p></div>
        <div class="lg-box why"><h4>Why it works</h4><p>Mathematically, net daily flow is unchanged — where OTC crossing wins is <b>gross lumpy execution</b>: it eliminates investor market-sell air pockets, pays <b>0 bps</b> execution cost (beating CoW's 5.1 bps), and keeps investor tokens off exchange deposit addresses (zero front-running panic).</p></div>
        <div class="lg-box miss"><h4>What could go wrong</h4><p>Affiliate buybacks need clean Legal sign-off (arm's-length independent TWAP oracle + board approval in April); investors may still sell on CEX if they want intra-week liquidity faster than monthly crossing windows.</p></div>
      </div>
    </div>

    <div class="lever">
      <div class="lever-head"><h3>Lever 4 · Morpho $7.24m Concentration Guardrail + Anti-Farming Voyage 2</h3><span class="pill warn">Jan – Jun 2027</span></div>
      <div class="logic-grid" style="margin:6px 0 0">
        <div class="lg-box do"><h4>What we do</h4><p>Reconcile <code>0xc99882e7</code> internally on Day 30; either stage deleveraging / collateral top-up (pushing liq &lt;$10) or pre-fund an automated Base USDC keeper backstop. Convert Voyage ecosystem grants to <b>usage-indexed continuous streams</b> gated by paid API overflow.</p></div>
        <div class="lg-box why"><h4>Why it works</h4><p>Drops forced Morpho cascade risk to <b>0%</b> (removing the -44% air pocket) and stops milestone-farming grant recipients (the Stellar SCF failure mode) from adding a second sell wave on top of July 2027 unlocks.</p></div>
        <div class="lg-box miss"><h4>What could go wrong</h4><p>If <code>0xc99882e7</code> is an independent whale who declines to deleverage, Venice cannot force closure — making Lever 2 (deeper Base DEX + Spot CEX bids) and standing keeper liquidity the mandatory backstop.</p></div>
      </div>
    </div>

    <!-- Intervention Matrix Heatmap -->
    <div class="chart-box">
      <div class="chart-title">Intervention Heatmap: 12-Month Structural Impact Under 100% Unlock Selling (Physical Spot+DEX Only)</div>
      <div class="chart-sub">Columns = Monthly Burn / OTC Crossing ($0.95m–$4.70m/mo vs $4.67m unlock) · Rows = Physical Spot+DEX 2% Bid Depth ($1.53m–$5.00m)</div>
      <div class="tw" style="margin:0">
        <div class="hm-grid">
          <div></div>
          <div class="hm-hdr">$0.95m/mo<br><small>20% of full release</small></div>
          <div class="hm-hdr">$1.30m/mo<br><small>28% of full release</small></div>
          <div class="hm-hdr">$2.00m/mo<br><small>43%</small></div>
          <div class="hm-hdr">$3.00m/mo<br><small>64%</small></div>
          <div class="hm-hdr">$4.00m/mo<br><small>86%</small></div>
          <div class="hm-hdr">$4.70m/mo<br><small>101%</small></div>

          <div class="hm-rowlbl">$5.00m<small>3.3&times; today</small></div>
          <div class="hm-cell hm-r2"><b>-3.7%</b><small>6m -1.8%</small></div>
          <div class="hm-cell hm-r2"><b>-3.4%</b><small>6m -1.7%</small></div>
          <div class="hm-cell hm-r1"><b>-2.8%</b><small>6m -1.4%</small></div>
          <div class="hm-cell hm-r1"><b>-1.9%</b><small>6m -1.0%</small></div>
          <div class="hm-cell hm-r1"><b>-1.0%</b><small>6m -0.5%</small></div>
          <div class="hm-cell hm-r1"><b>-0.4%</b><small>6m -0.2%</small></div>

          <div class="hm-rowlbl">$4.00m<small>2.6&times; today</small></div>
          <div class="hm-cell hm-r2"><b>-5.1%</b><small>6m -2.5%</small></div>
          <div class="hm-cell hm-r2"><b>-4.6%</b><small>6m -2.3%</small></div>
          <div class="hm-cell hm-r2"><b>-3.8%</b><small>6m -1.9%</small></div>
          <div class="hm-cell hm-r1"><b>-2.6%</b><small>6m -1.3%</small></div>
          <div class="hm-cell hm-r1"><b>-1.4%</b><small>6m -0.7%</small></div>
          <div class="hm-cell hm-r1"><b>-0.6%</b><small>6m -0.3%</small></div>

          <div class="hm-rowlbl">$3.00m<small>2.0&times; today</small></div>
          <div class="hm-cell hm-r3"><b>-7.6%</b><small>6m -3.9%</small></div>
          <div class="hm-cell hm-r3"><b>-7.0%</b><small>6m -3.6%</small></div>
          <div class="hm-cell hm-r2"><b>-5.8%</b><small>6m -2.9%</small></div>
          <div class="hm-cell hm-r2 hm-pl"><span class="tag-mini tag-pl">PLAYBOOK</span><b>-4.0%</b><small>6m -2.0%</small></div>
          <div class="hm-cell hm-r1"><b>-2.2%</b><small>6m -1.1%</small></div>
          <div class="hm-cell hm-r1"><b>-0.9%</b><small>6m -0.5%</small></div>

          <div class="hm-rowlbl">$2.25m<small>1.5&times; today</small></div>
          <div class="hm-cell hm-r4"><b>-11.4%</b><small>6m -5.9%</small></div>
          <div class="hm-cell hm-r4"><b>-10.5%</b><small>6m -5.4%</small></div>
          <div class="hm-cell hm-r3"><b>-8.6%</b><small>6m -4.4%</small></div>
          <div class="hm-cell hm-r2"><b>-6.0%</b><small>6m -3.1%</small></div>
          <div class="hm-cell hm-r2"><b>-3.3%</b><small>6m -1.7%</small></div>
          <div class="hm-cell hm-r1"><b>-1.4%</b><small>6m -0.7%</small></div>

          <div class="hm-rowlbl">$1.53m<small>Today (Status Quo)</small></div>
          <div class="hm-cell hm-r5"><b>-19.0%</b><small>6m -10.1%</small></div>
          <div class="hm-cell hm-r5 hm-sq"><span class="tag-mini tag-sq">STATUS QUO</span><b>-17.5%</b><small>6m -9.3%</small></div>
          <div class="hm-cell hm-r4"><b>-14.4%</b><small>6m -7.7%</small></div>
          <div class="hm-cell hm-r4"><b>-10.0%</b><small>6m -5.3%</small></div>
          <div class="hm-cell hm-r2"><b>-5.5%</b><small>6m -2.9%</small></div>
          <div class="hm-cell hm-r1"><b>-2.3%</b><small>6m -1.2%</small></div>
        </div>
      </div>
      <div class="chart-foot">Model: Physical Spot+DEX only (no perps), Almgren–Chriss / Kyle &gamma;=1.65, 5,936 VVV/d unlock at 100% sold + 685 VVV/d emission sell, &sigma;=6.76%/d.</div>
    </div>
  </section>

  <!-- STEP 5 -->
  <section class="step" id="s5">
    <div class="step-hdr">
      <h2><span class="step-num">Step 5</span>Q1–Q3 2027 Execution Calendar &amp; Exit Gates</h2>
      <span class="step-tag">Jan 2027 &rarr; Sep 2027</span>
    </div>
    <div class="tw">
      <table>
        <thead><tr><th>Window</th><th>Concrete Deliverable</th><th>Owners</th><th>Verifiable Exit Gate</th><th>Fallback If Blocked</th></tr></thead>
        <tbody>
          <tr><td><b>Jan 2027</b><br><small>Q1 · Immediate</small></td><td>Pilot <b>$500 buyback batches</b> (CoW/agg, 1% cap); reconcile <code>0xc99882e7</code> Morpho risk &amp; <code>TRN-2</code> MM loan; publish monthly burn-vs-revenue line.</td><td>Token Eng + Eng + Treasury</td><td>Verified Base burn cost &lt;10 bps; written Morpho borrower plan.</td><td>If CoW API delayed, route via Odos/1inch DEX aggregator (~6.9 bps).</td></tr>
          <tr><td><b>Feb – Mar 2027</b><br><small>Q1 · Liquidity</small></td><td>Negotiate &amp; sign <b>Physical Spot+DEX MM SLA</b> ($3.0m–$3.5m @ 2%, 0% perp credit, 75% down-day floor); deploy 5m L2 + Base tick-walk SLA monitor.</td><td>Token Eng + Treasury</td><td>7 consecutive days &ge;$3.0m Spot+DEX @ 2% verified by independent collector.</td><td>Add Venice-owned Base Slipstream USDC/VVV liquidity directly from treasury if CEX MM fees are too high.</td></tr>
          <tr><td><b>Apr – May 2027</b><br><small>Q2 · Crossing</small></td><td>Draft &amp; approve <b>OTC Burn-to-Unlock Crossing Facility</b> (TWAP oracle pricing); ship usage-indexed Voyage 2 streaming contracts.</td><td>Token Eng + Legal + Finance</td><td>Signed TWAP crossing term sheet with Series A holders; audited stream contract.</td><td>If legal blocks direct affiliate crossing, execute burns via automated TWAP limit bids on Coinbase/Aero during unlock windows.</td></tr>
          <tr><td><b>Jun 2027</b><br><small>Q2 · T-30d Drill</small></td><td>Dry-run <b>$500k OTC burn settlement</b>; re-calibrate Spot-Only simulator on live June depth &amp; internal GPU margins; verify Morpho guardrail.</td><td>Token Eng + Ops</td><td>Zero-slippage test burn on Base; Morpho exposure &lt;10% of 10% physical bid depth.</td><td>Pre-stage Base USDC standing keeper bids at $15–$17 prior to July 1.</td></tr>
          <tr><td><b>Jul – Sep 2027</b><br><small>Q3 · Live Ops</small></td><td>Operate monthly OTC burn-to-unlock crossing; publish automated <b>Monthly Unlock vs. Burn Parity Memo</b>; enforce MM SLA clawbacks.</td><td>Token Eng</td><td>Net open-market unlock flow kept &lt;0.25% of physical Spot+DEX ADV.</td><td>Trigger pre-approved burn-share bump or supplemental DEX liquidity if 14d rolling drag exceeds -8%.</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- STEP 6 -->
  <section class="step" id="s6">
    <div class="step-hdr">
      <h2><span class="step-num">Step 6</span>Guarantees, Formal Verification Boundaries &amp; Day-30 Calibration</h2>
      <span class="step-tag">Honest Epistemic Audit</span>
    </div>
    <p style="margin-top:0;color:var(--ink2)"><b>Never confuse smart-contract formal proofs with empirical market simulations.</b> Lean 4 proves deterministic code invariants; market simulators forecast human selling and order-book refill under uncertainty.</p>
    <div class="tw">
      <table>
        <thead><tr><th>Component</th><th>Lean 4 / Halmos?</th><th>On-Chain / Empirical Check?</th><th>External 3rd-Party Audit?</th><th>Exact Boundary &amp; Honest Caveat</th></tr></thead>
        <tbody>
          <tr><td><b>Timelock 10d Floor (<code>FV-2</code>)</b></td><td><span class="pill good">YES</span></td><td><span class="pill good">YES</span> (fork-simulated)</td><td><span class="pill warn">IN PROGRESS</span> (Trust)</td><td>Lean 4 proves 10d floor (<code>0 sorry</code>); Halmos 6/6 on post-A1 bytecode. Fork impersonated Safe/MultiSend; live Safe execution still requires signer + auditor review.</td></tr>
          <tr><td><b>Staking Conservation (<code>FV-1</code>, <code>IMPL-1</code>)</b></td><td><span class="pill warn">PARTIAL</span></td><td><span class="pill good">YES</span></td><td><span class="pill crit">NO</span></td><td><code>FV-1</code> proves reward conservation within 4 wei; <code>IMPL-1</code> Halmos 19/24 proved, 5 timed out. <code>AUDIT-1/2/3</code> are internal desk reviews, not third-party audits.</td></tr>
          <tr><td><b>Burn-Bot Audit (<code>BB-1..3</code>)</b></td><td>N/A</td><td><span class="pill good">YES</span> (3-way verified)</td><td>Internal adversarial check</td><td>904,360 swaps, 971 LP snapshots, 28,070 post-Dec-14 swaps vs Coinbase 1m, 18,020 Safe CoW fills.</td></tr>
          <tr><td><b>Depth &amp; Oracles (<code>MS-1/2/9</code>, <code>OR-2</code>)</b></td><td>N/A</td><td><span class="pill good">YES</span> (0.000% Quoter gap)</td><td>Internal adversarial check</td><td>Base DEX tick-walk matches Uniswap <code>QuoterV2</code> to 0.000%; 2–3 Spot CEX APIs truncate past 2%; <code>MS-2</code> covers Binance perp history only.</td></tr>
          <tr><td><b>2027 Unlock Simulator (This Page)</b></td><td><span class="pill crit">NO</span> (unprovable)</td><td><span class="pill good">Calibrated on 2026 data</span></td><td><span class="pill crit">NO</span></td><td>Empirical Almgren–Chriss / Kyle scenario tool. Only accounting identities (supply, strike floor, burn math) are exact; &gamma; and sell-through are behavioral.</td></tr>
        </tbody>
      </table>
    </div>

    <div class="callout" style="background:color-mix(in srgb,var(--accent) 8%,var(--surface));border-color:color-mix(in srgb,var(--accent) 32%,var(--border))">
      <b>What unlocks on Day 30 with internal Venice access (turning this into a production desk):</b>
      (1) <b>Legal cap table:</b> exact Series A grant/warrant cliff dates &amp; cashless-exercise terms;
      (2) <b>Treasury &amp; MM logs:</b> real Coinbase/Kraken fill logs to fit venue-specific &gamma; and resolve <code>TRN-2</code>;
      (3) <b>Finance GPU COGS:</b> exact gross-margin curve to size margin-gated burn tiers safely;
      (4) <b>Morpho borrower reconciliation:</b> confirm <code>0xc99882e7</code> ownership and deleveraging plan.
    </div>
  </section>
</div>
</body>
</html>
"""
