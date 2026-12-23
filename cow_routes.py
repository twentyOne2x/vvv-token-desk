"""Observed CoW routes on Base, separate from the burn bot counterfactual."""
import csv
import hashlib
import json
from pathlib import Path

LEDGER = Path(__file__).parent / 'research/cow-routing-20261222/cow-routing.csv'
DIGEST = 'c0dc457c83ef2b61551e9b7b58ea0d3e55a18f0c535d3758aaf0c594061b5ecc'
SAFE = '0x35fb3b67c57849bf57eb24b061eef0b5e560dc57'
GP = '0x9008d19f58aabd9ed0d60971565aa8510560ab41'
BASE = 'https://basescan.org/address/'
SOURCES = {
    'wintermute_label': ('0x51c72848c68a965f66fa7a88855f9f7784502a7f', 'Wintermute-labeled address'),
    'uniswap_v4': ('0x498581ff718922c3f8e6a244956af099b2652b2b', 'Uniswap v4 PoolManager'),
    'slipstream': ('0xc5de7f0514e7531dea5d71a30597c4cf131f533a', 'Aerodrome Slipstream · VVV/USDC'),
    'venice_pool': ('0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce', 'Aerodrome · VVV/WETH (Venice LP)'),
}


def routing(out):
    data = LEDGER.read_bytes()
    # The browser reads a restricted, unquoted CSV generated from public receipts.
    if hashlib.sha256(data).hexdigest() != DIGEST or b'"' in data:
        raise ValueError('Reconcile the settlement snapshot before publishing')
    rows = list(csv.DictReader(data.decode().splitlines()))
    n = len(rows)
    txs = len({r['tx'] for r in rows})
    hits = [sum(int(r[k]) for k in SOURCES) for r in rows]
    mixed, other = sum(h > 1 for h in hits), hits.count(0)
    if (n, txs, mixed, other) != (2442, 2435, 115, 352):
        raise ValueError('Check the Safe counts and routing links')
    (out / 'data/cow-routing.csv').write_bytes(data)
    bars, options = [], []
    for key, (address, label) in SOURCES.items():
        group = [r for r in rows if address in r['vvv_sources'].split('|')]
        direct = sum(address in r['sent_vvv_to_settlement'].split('|') for r in group)
        count = len(group)
        if any((r[key] == '1') != (address in r['vvv_sources'].split('|')) for r in rows):
            raise ValueError(f'Source flag mismatch for {label}')
        bars.append(f"""<div class="route-row">
<a target="_blank" rel="noopener" href="{BASE}{address}">{label}</a>
<b>{count:,} <span>({count/n:.1%})</span></b>
<div class="route-track" aria-hidden="true"><i style="width:{100*direct/n:.4f}%"></i><i style="width:{100*(count-direct)/n:.4f}%"></i></div>
<small>{direct:,} direct · {count-direct:,} via another address</small></div>""")
        options.append(f'<option value="{key}">{label} ({count:,})</option>')
    names = {a: name for a, name in SOURCES.values()}
    names.update({SAFE: 'Venice Safe', GP: 'CoW settlement'})
    return STYLE + f"""
<section id="cow-routing" aria-labelledby="route-title">
<div class="route-tag">Observed on Base · Nov 22 – Dec 22, 2026 UTC</div>
<h2 id="route-title">VVV sources across 2,442 CoW fills</h2>
<p>This is Venice’s <a href="{BASE}{SAFE}">existing CoW Safe</a>, separate from the $4 bot in the simulation. It spent <b>535,525 USDC</b> for <b>21,679.98 VVV</b> across {n:,} fills in {txs:,} settlement transactions.</p>
<div class="route-flow">
<div><b>USDC out</b><span>Venice Safe → CoW settlement</span></div>
<div><b>VVV in</b><span>One or more sources → CoW settlement → Venice Safe</span></div>
</div>
<p>A <a href="https://docs.cow.fi/cow-protocol/concepts/introduction/solvers">solver</a> finds a way to fill the order. We traced the VVV that reached CoW back to the addresses below and others. A solver can use several sources in one settlement.</p>
<h3>Fills involving each source</h3>
<p class="nt">Share of {n:,} fills by count. A fill can appear in several bars. Percentages measure how often a source appeared, regardless of trade size.</p>
<div class="route-key"><span>Direct to CoW</span><span>Via another address</span></div>
{''.join(bars)}
<p><b>{n-other:,} fills</b> involved at least one of these four sources, including <b>{mixed} with two or more</b>. The other <b>{other}</b> involved only addresses outside this list.</p>
<p class="nt"><a href="https://arkm.com/explorer/address/{SOURCES['wintermute_label'][0]}">Arkham labels the first address Wintermute</a>. A label alone cannot establish the trading counterparty. The <a href="https://developers.uniswap.org/docs/protocols/v4/concepts/poolmanager">v4 manager</a> serves many pools. Venice provides liquidity in the <a href="#lp-rebate">VVV/WETH pool</a> and can earn fees on that leg.</p>
<div id="route-view" class="lead">
<h3>Follow a fill</h3>
<p>On Nov 22, a <a href="https://basescan.org/tx/0x112291bad1bad700b222a5ad1e630f0cbe49cf8224b01e3e52b290a7859d61fb">250 USDC purchase</a> returned 9.9262 VVV. Uniswap v4, Slipstream and a third address all sent VVV to CoW. That one fill counts in two bars.</p>
<div id="route-controls" hidden>
<label for="route-filter">Show fills</label>
<select id="route-filter"><option value="mixed">Multiple highlighted sources ({mixed})</option>{''.join(options)}
<option value="other">Other sources only ({other})</option><option value="all">All Safe fills ({n:,})</option></select>
<div class="route-pages"><button id="route-prev" type="button">Previous</button><span id="route-count"></span><button id="route-next" type="button">Next</button></div>
<div id="route-detail" aria-live="polite"></div></div>
<button id="route-load" type="button">Explore all {n:,} fills</button>
<span id="route-status" role="status"></span>
</div>
<a href="/data/cow-routing.csv" download>Download {n:,} observed fills (CSV)</a>
<details><summary>How to read the receipts</summary>
<p>We matched each CoW trade to its order and checked the Safe’s USDC sent and VVV received against the transaction totals. Seven transactions each contained two Safe fills. The first fill was Nov 22 at 11:10:33 UTC and the last was Dec 22 at 10:56:24 UTC.</p>
<p>Starting at the <a href="{BASE}{GP}">CoW settlement contract</a>, we followed VVV transfers backward in log order. We kept addresses on those paths that sent more VVV than they received in the transaction. “Direct” means the source itself sent VVV to CoW. Otherwise an intermediary forwarded VVV.</p>
<p>We count each source once for every Safe fill in the same settlement. A path shows how VVV could have reached CoW. Pooled balances and other orders prevent exact allocation to a specific order. The CSV separates paths with a vertical bar and lists one observed path per source. Only three settlements included a CoW order selling VVV.</p>
<p><a href="#cow-forensics">Safe fees and the 10 bp partner charge</a> · <a href="#replay">Back to the simulated batches</a></p></details>
</section>
""" + SCRIPT.replace('__NAMES__', json.dumps(names)).replace('__KEYS__', json.dumps(list(SOURCES)))


STYLE = """<style>
#cow-routing{--green:#10785f;--blue:#6184ad;--line:#8595a655;line-height:1.45;font-variant-numeric:tabular-nums;border-top:1px solid var(--line);margin:2rem 0;padding-top:1.6rem;scroll-margin:12px}
#cow-routing h2{border:0;font-size:clamp(1.55rem,4vw,2rem);line-height:1.18;margin:.4rem 0}
#cow-routing h3{margin:1rem 0 .45rem;font-size:1.1em}
#cow-routing p{margin:.65rem 0 1rem}
.route-tag{font-size:.77em;letter-spacing:.065em;color:var(--green);font-weight:600;text-transform:uppercase}
.route-flow{border-left:3px solid var(--green);padding-left:14px}
.route-flow div{display:grid;grid-template-columns:6em 1fr;padding:4px 0}
.route-flow b{color:var(--green)}
.route-row{padding:10px 0;border-top:1px solid var(--line);display:grid;grid-template-columns:1fr auto;gap:6px 12px;align-items:center}
.route-row b{text-align:right}
.route-row b span{font-weight:400}
.route-track{display:flex;height:10px;border-radius:4px;overflow:hidden;background:#8194aa28}
.route-track i,.route-key span:before{background:var(--green)}
.route-key{display:flex;flex-wrap:wrap;gap:5px 16px;font-size:.81em;margin:.4rem 0}
.route-key span:before{content:'';display:inline-block;width:10px;height:10px;margin-right:6px;border-radius:2px}
.route-track i+i,.route-key span+span:before{background:var(--blue)}
.route-row small{font-size:.81em;text-align:right}
#route-view h3{margin-top:0}
#route-view select,#route-view button{border:1px solid var(--line);background:transparent;color:inherit;font:inherit;font-size:.92em;cursor:pointer;border-radius:7px;min-height:44px;padding:.4em .72em}
#route-view select{width:100%;margin:.3rem 0 .65rem;background:Canvas;color:CanvasText}
#route-view button:disabled{opacity:.55;cursor:default}
#route-view button:hover:not(:disabled){border-color:var(--green)}
#route-view #route-load{background:var(--green);color:white;border:0}
.route-pages{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;font-size:.92em;gap:4px}
#route-detail{overflow-wrap:anywhere;border-top:1px solid var(--line);margin-top:.7rem;font-size:.94em}
#route-detail ul{padding-left:1.1rem}
#route-detail li{margin:.5rem 0}
#cow-routing details{margin:1rem 0;font-size:.94em}
#cow-routing summary{cursor:pointer;font-weight:600}
@media(max-width:650px){.route-row{font-size:.91em}.route-row b span{display:block;font-size:.88em}.route-row small,.route-track{grid-column:1/-1;text-align:left}.route-flow div{display:block}.route-flow b{display:block}#route-view{padding:12px}.route-pages{font-size:.86em}}
@media(prefers-color-scheme:dark){#cow-routing{--green:#69d5b8;--blue:#8eaade}#route-view #route-load{color:#0b211b}}
</style>"""


SCRIPT = r"""<script>
(() => {
  const names = __NAMES__, flags = __KEYS__;
  const by = id => document.getElementById('route-' + id);
  const filter = by('filter'), load = by('load'), detail = by('detail');
  const fmt = n => Number(n).toLocaleString('en-US', {maximumFractionDigits: 6});
  const el = (tag, text) => {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  };
  function link(url, label) {
    const a = el('a', label);
    a.href = url;
    a.target = '_blank';
    a.rel = 'noopener';
    return a;
  }
  function address(a) {
    const node = link('https://basescan.org/address/' + a, names[a] || a.slice(0,8) + '…' + a.slice(-4));
    node.title = a;
    return node;
  }
  let rows, shown, index;
  function show(i) {
    index = i;
    const r = shown[i];
    by('prev').disabled = i === 0;
    by('next').disabled = i === shown.length - 1;
    by('count').textContent = fmt(i + 1) + ' of ' + fmt(shown.length);
    const description = el('p', r.utc.replace('T',' ').replace('Z',' UTC') + ' · ');
    description.append(link('https://basescan.org/tx/' + r.tx, 'Base receipt'), ' · ',
      link('https://explorer.cow.fi/base/orders/' + r.order_uid, 'CoW order'));
    const amounts = el('b', fmt(r.usdc_spent) + ' USDC → ' + fmt(r.vvv_received) + ' VVV');
    const solver = el('p', 'Solver ');
    solver.append(address(r.solver), ' · ' + fmt(r.usdc_spent / r.vvv_received) + ' USDC per VVV');
    const paths = el('ul','');
    for (const path of r.vvv_paths_to_settlement.split('|')) {
      const row = el('li','');
      for (const a of path.split('>')) row.append(address(a), ' → ');
      row.append(address('__SAFE__'));
      paths.append(row);
    }
    const note = el('small', 'One possible VVV path per source. The amount above is the total for this fill.');
    if (r.safe_fills_in_tx !== '1') note.append(' Two Safe fills shared this transaction.');
    detail.replaceChildren(description, amounts, solver, paths, note);
  }
  function select() {
    const key = filter.value;
    shown = rows.filter(r => {
      const n = flags.filter(k => r[k] === '1').length;
      return key === 'mixed' ? n > 1 : key === 'other' ? !n : key === 'all' || r[key] === '1';
    });
    show(0);
  }
  filter.onchange = select;
  by('prev').onclick = () => show(index - 1);
  by('next').onclick = () => show(index + 1);
  load.onclick = async () => {
    load.disabled = true;
    by('status').textContent = ' Loading receipts…';
    try {
      const res = await fetch('/data/cow-routing.csv');
      if (!res.ok) throw Error();
      const lines = (await res.text()).trim().split(/\r?\n/);
      const header = lines.shift().split(',');
      if (lines.length !== 2442) throw Error();
      rows = lines.map(line => {
        const cells = line.split(',');
        if (cells.length !== header.length) throw Error();
        return Object.fromEntries(header.map((k,i) => [k,cells[i]]));
      });
      select();
      by('controls').hidden = false;
      load.hidden = true;
      by('status').textContent = '';
      filter.focus({preventScroll:true});
    } catch {
      load.disabled = false;
      by('status').textContent = ' Could not load the fills. Try again or download the CSV below.';
    }
  };
})();
</script>""".replace('__SAFE__', SAFE)
