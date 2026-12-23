"""Public Base execution archive, live simulator inputs and settlement comparison."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import zipfile

D = Path(__file__).resolve().parent
FILES = {
    'VVV-Auction-27691495-evidence.zip': '694d70a2185b0ee0938e32e5e9f0c1c1426785e49aba9cd7d37a2eea70d8eacb',
    'VVV-CoW-fills.zip': '1bdfd385ab8cf2840371fd3706ef683432e5570129700ddbd9b6059d8b02ae7f',
    'VVV-replay.zip': 'b294322b779954b3093383ba7b249eb0db84efb30c87d3de139b75b5c6b32ddc',
}


def public_text(path):
    """The existing public-copy gate must also inspect each decompressed archive member."""
    if path.suffix != '.zip':
        yield path.read_text()
        return
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            if any(part in ('', '.', '..') for part in entry.filename.split('/')) or chr(92) in entry.filename:
                raise ValueError(f'Unexpected archive path in {path.name}')
            yield entry.filename
            content = archive.read(entry)
            if entry.filename.endswith('.gz'):
                content = gzip.decompress(content)
            yield content.decode('utf-8')


def execution_study(out):
    data = out / 'data'
    for name, digest in FILES.items():
        src = D / 'research' / 'execution-20261222' / name
        if hashlib.sha256(src.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Reconcile the public study with {name}')
        shutil.copyfile(src, data / name)
    from swap_legs import export
    raw = D / 'research/burn-replay-20261222/base-weth.ndjson.gz'
    with zipfile.ZipFile(data / 'VVV-swap-legs.zip', 'w') as bundle:
        for path in (raw, D / 'swap_legs.py'):
            bundle.writestr(zipfile.ZipInfo(path.name), path.read_bytes())
    # Read the same files that a reader downloads, without leaking a scratch file into the site.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        shutil.copyfile(raw, folder / raw.name)
        shutil.copyfile(data / 'VVV-replay.zip', folder / 'VVV-replay.zip')
        amounts = export(folder)
        for key, expected in {'first_gap': 62909, 'second_gap': 105731, 'second_fee': 103700,
                              'lp_credit': 100822, 'other_lp': 2878, 'second_price_gap': 2031,
                              'second_net': 4909, 'fill_and_timing': 13631, 'before_gas': 54187,
                              'gas': 8595, 'net': 62782}.items():
            if round(amounts[key]) != expected:
                raise ValueError(f'Check buyback leg {key} before publishing')
        shutil.copyfile(folder / 'buyback-legs.csv', data / 'buyback-legs.csv')
    with zipfile.ZipFile(data / 'VVV-CoW-fills.zip') as archive:
        with archive.open('CoW-fills.csv') as stream:
            rows = list(csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8')))
    with (data / 'cow-routing.csv').open() as stream:
        routes = {r['order_uid']: r['tx'] for r in csv.DictReader(stream)}
    recent = [r for r in rows if r['uid'] in routes]
    if {r['uid']: r['tx'] for r in recent} != routes or len(recent) != 2442:
        raise ValueError('Safe routing and settlement ledgers disagree')
    recent.sort(key=lambda r: r['utc'], reverse=True)
    keys = ('utc tx usdc vvv usdc_per_vvv close_cost_bp quote_shortfall_bp solver vvv_net_sources '
            'vvv_sellers usdc_net_receivers uid partner_vvv pi_vvv volume_vvv limit_vvv net_quote_vvv '
            'seconds trade_count transferred_to_gp_by cb_close other_owners opp_vvv safe_orders').split()
    with (data / 'buyback-replay.csv').open() as stream:
        sim = list(csv.DictReader(stream))
    model = {'fills': [{k: r[k] for k in keys} for r in recent], 'sim': sim,
             'month': [], 'current': [], 'prior': []}
    with (data / 'fee-daily.csv').open() as stream:
        for r in csv.DictReader(stream):
            if r['pause']!='0':
                continue
            window = {'history':'month', '30':'prior', '86':'current'}[r['fee']]
            model[window].append(dict(clip=r['size'], day=r['day'], phase=r['phase'], lag=r['lag'], usd=r['usd'],
                bot_vvv=r['bot_vvv'], batch_vvv=r['model_vvv'], extra_burn_usd=r['extra_usd'], lp=r['lp'],
                gas=r['gas'], net=r['net'], timing_bp=r['timing_bp'], first_fee=r['first_fee'], second_fee=r['second_fee']))
    template = (D / 'buyback_lab.html').read_text()
    (out / 'buyback-lab.html').write_text(template.replace('__DATA__', json.dumps(
        model, separators=(',', ':')).replace('<', r'\u003c')))
    with zipfile.ZipFile(data / 'VVV-Auction-27691495-evidence.zip') as archive:
        competition = json.loads(archive.read('comp.json'))
        trade = json.loads(archive.read('buy_trade.json'))[0]
        order = json.loads(archive.read('venice.json'))
    gaps = [r for r in rows if r['quote_shortfall_bp']]
    if (len(rows), len(gaps), sum(float(r['quote_shortfall_bp']) > 500 for r in gaps),
        sum(float(r['quote_shortfall_bp']) > 1000 for r in gaps)) != (18286, 18277, 8, 2):
        raise ValueError('Check historical quote coverage')
    worst = max(gaps, key=lambda r: float(r['quote_shortfall_bp']))
    if worst['tx'] != trade['txHash'] or trade['orderUid'] != order['uid'] or int(competition['auctionId']) != 27691495:
        raise ValueError('Check the May settlement')
    return AUCTION.replace('ORDER_UID', order['uid']).replace('TX_HASH', trade['txHash'])


AUCTION = """
<style>
#auction-27691495{border-top:1px solid #8595a655;margin:2rem 0;padding-top:1.6rem;scroll-margin:12px;line-height:1.52;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
#auction-27691495 h2{border:0;font-size:clamp(1.6rem,4vw,2rem);line-height:1.15;margin:.45rem 0}
#auction-27691495 h3{margin:1.15rem 0 .4rem}
#auction-27691495 p{margin:.65rem 0}
#auction-27691495 summary{cursor:pointer;font-weight:650;padding:.6rem 0}
#auction-27691495 details{border-top:1px solid #8595a655}
.aq-bars{display:grid;grid-template-columns: minmax(0,1fr) auto;gap:.45rem .7rem;align-items:center;margin:1.1rem 0}
.aq-bars div{background:#8494a428;height:9px;border-radius:4px;grid-column:1/-1;margin-bottom:.3rem}
.aq-bars i{display:block;height:100%;border-radius:4px;background:#5783b9}
.aq-bars div:first-of-type i{background:#c96632}
.aq-bars div:last-of-type i{background:#128564}
.aq-try{border:1px solid #21836c88;background:#2082660b;border-radius:12px;padding:1rem;margin:1rem 0}
.aq-try select{font:inherit;background:Canvas;color:CanvasText;border:1px solid #82929e99;border-radius:6px;min-height:44px;padding:.3rem .6rem;max-width:100%}
.aq-try output{display:block;margin-top:.7rem;font-weight:650}
</style>
<section id="auction-27691495" aria-labelledby="aq-title">
<div class="route-tag">Base · May 28, 2026 · Auction 27,691,495</div>
<h2 id="aq-title">100 USDC bought 3.07 VVV against a 6.36 VVV quote</h2>
<p>Venice received <b>51.70% less VVV</b> than CoW’s fee-adjusted quote. A minimum of <b>6.299 VVV</b> on this order would have blocked the fill and allowed the runner-up’s proposed amount.</p>
<div class="aq-bars">
<span>Venice received</span><b>3.073231 VVV</b><div><i style="width:48.30%"></i></div>
<span>Runner-up offered</span><b>6.328038 VVV</b><div><i style="width:99.45%"></i></div>
<span>Adjusted quote</span><b>6.362753 VVV</b><div><i style="width:100%"></i></div>
</div>
<p>Venice paid <b>$32.54 per VVV</b>. At the <a href="https://api.exchange.coinbase.com/products/VVV-USD/candles?granularity=60&amp;start=2026-05-28T18:09:00Z&amp;end=2026-05-28T18:14:00Z">18:11 UTC Coinbase close</a> of $15.7288, the missing 3.289521 VVV was worth $51.74. The <a href="#safe-fees">10 bp partner fee</a> accounted for just 0.003076 VVV.</p>
<h3>The seller received 50.50 USDC more than the next bid offered</h3>
<p>Both leading bids covered the same two orders. The winning solver directly matched the Safe’s 100 USDC against 3.076923 VVV from the seller. The seller received 50.50 USDC more than the runner-up proposed. The <a href="https://basescan.org/tx/TX_HASH#eventlog">four transfers</a> show no payment of the $51 gap to the solver. Compensation outside this settlement is a separate question.</p>
<div class="tw"><table><thead><tr><th>Wallet proceeds</th><th class="num">Settled</th><th class="num">Runner-up</th></tr></thead><tbody>
<tr><th scope="row">Venice · VVV</th><td class="num">3.073231</td><td class="num">6.328038</td></tr>
<tr><th scope="row">Seller · USDC</th><td class="num">98.892112</td><td class="num">48.390393</td></tr>
</tbody></table></div>
<p>CoW scored both orders together. At auction prices, Venice’s contribution fell by 50.672 USDC equivalent while the seller’s rose by 51.455. That put the winner ahead by <b>0.783 USDC equivalent</b>.</p>
<details><summary>How the fees changed the ranking</summary>
<p>The <a href="https://api.cow.fi/base/api/v2/solver_competition/27691495">three submitted solutions</a> valued VVV at 15.549717 USDC for scoring. For each order, add applicable fees back to output, subtract its signed minimum and convert the difference at auction prices.</p>
<div class="tw"><table><thead><tr><th>Score in USDC equivalent</th><th class="num">Winner</th><th class="num">Runner-up</th></tr></thead>
<tbody><tr><th scope="row">Venice</th><td class="num">47.827736</td><td class="num">98.499859</td></tr>
<tr><th scope="row">Seller</th><td class="num">78.243587</td><td class="num">26.788243</td></tr>
<tr><th scope="row">Total</th><td class="num">126.071323</td><td class="num">125.288102</td></tr></tbody></table></div>
<p>Wallet proceeds alone favored the runner-up by 0.11 USDC. The winner’s seller-side fees added back 1.098702 USDC, including 0.979909 for price improvement, versus about 0.145077 under the other bid. This reversed the ranking.</p>
<p>The <a href="https://github.com/cowprotocol/services/blob/8b0b9f46208b69172bfe262a25be4245ee2f6f6d/crates/winner-selection/src/arbitrator.rs#L59-L105">fairness check</a> compares each direction to standalone bids. The third bid offered the seller 48.231254 USDC. No standalone USDC-to-VVV bid set a floor for Venice. CoW recorded all three bids as unfiltered. The calculation reproduces the published scores. The deployed server revision remains unknown.</p></details>
<h3>Set a minimum on every TWAP slice</h3>
<p>The <a href="https://api.cow.fi/base/api/v1/orders/ORDER_UID">order</a> required only 0.0011284411 VVV. Its metadata recorded 99.99% tolerance. Check a fresh independent market price before each slice, allow for fees and enforce the minimum net VVV in the signed order. Skip stale orders or request a new quote.</p>
<div class="aq-try"><label for="aq-limit"><b>Replay the two bids</b> · Minimum output</label><br>
<select id="aq-limit"><option value="1">1% below adjusted quote</option><option value="0">Full adjusted quote</option><option value="5">5% below adjusted quote</option><option value="actual">Original order minimum</option></select>
<output for="aq-limit" id="aq-result">6.299125 VVV minimum · Winner blocked · Runner-up eligible</output>
<p class="nt">This illustration uses the recorded CoW reference. Changing the limit could change the bids. An eligible offer does not guarantee a fill.</p></div>
<p><b>Request a fairness and reimbursement review from CoW.</b> This was the worst of 18,277 comparable fills from Nov 7, 2025 through Dec 22, 2026. Eight missed by more than 5%, two by more than 10%. Nine more fills lacked comparable quotes. The records establish neither misconduct nor eligibility for repayment.</p>
<details><summary>Check the pool quote, transfers and other orders</summary>
<p>Two archive providers returned 6.355278 VVV for 100 USDC through Aerodrome’s USDC/WETH and WETH/VVV pools one block before settlement. That includes pool fees and excludes gas, CoW fees and inclusion risk. The gap was $51.62 versus the pool and $51.19 versus the rival bid at the same minute close.</p>
<p>Base block 46,601,282 at 18:11:51 UTC has two Trade events (logs 447–448), four transfers (449–452) and settlement (453). The difference between incoming and outgoing amounts at settlement was 1.107888 USDC and 0.003691662 VVV.</p>
<p>Of 17 settlements with an opposing VVV seller, this was the only one more than 1% short. The same seller appeared twice more with gaps of 0.12% or less. Two archive reads found no shared listed Safe owners at the prior block. That cannot establish control or intent.</p>
<p>Extract the auction archive and run <code>python3 verify.py</code> with Python 3.11 or later. It checks all three scores, both order IDs and the receipt against saved data. The archive includes the source URLs and quote calculations.</p></details>
<p><a href="/data/VVV-Auction-27691495-evidence.zip" download>Download the auction and scoring code</a> · <a href="/data/VVV-CoW-fills.zip" download>All 18,286 fills</a> · <a href="/buyback-lab.html#explorer">Inspect recent prices</a></p>
</section>
<script>
document.getElementById('aq-limit').addEventListener('change', function () {
  const minimum = this.value === 'actual' ? 0.0011284411 : 6.362752682354182 * (1 - Number(this.value)/100);
  document.getElementById('aq-result').textContent = minimum.toFixed(6) + ' VVV minimum · Winner ' +
    (3.073231414693145 >= minimum ? 'eligible' : 'blocked') + ' · Runner-up ' + (6.328038411976258 >= minimum ? 'eligible' : 'blocked');
});
</script>
"""

def refill_study(out):
    """Serve the existing frozen market model with its two offline entry points."""
    src = D / 'research' / 'vesting-market-20261218'
    members = ('snapshot.json', 'refill.py', 'market-observations.md', 'liquidity-renewal.md',
               'independent-reset-timing/replay.py', 'independent-reset-timing/frame.json')
    with zipfile.ZipFile(out / 'data/refill-replay.zip', 'w') as archive:
        for name in members:
            archive.writestr(zipfile.ZipInfo(name), (src / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
        archive.writestr(zipfile.ZipInfo('README.md'), (
            'Run with Python 3.11+ from this directory. No network access is needed.\n\n'
            '    python3 refill.py\n'
            '    python3 independent-reset-timing/replay.py > result.json\n'
            '    diff -u independent-reset-timing/frame.json result.json\n\n'
            'The first command prints the joint refill cases. The second reproduces the eight '
            'independent cases. Both use the frozen December 16 snapshot. '
            'The July 2027 planner is a separate model on the desk.\n'))
    shutil.copyfile(D / 'refill_study.html', out / 'refill-study.html')
