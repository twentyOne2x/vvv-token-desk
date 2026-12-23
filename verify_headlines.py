"""Reconcile the dated executive claims with the published data before release."""
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_headline import require, verify


def verify_desk(root):
    root = Path(root)
    public = root / 'public-site'
    names = verify(root / 'headline-review.json', root)
    require(names == {'staking', 'buybacks', 'liquidity', 'replay', 'calculator'},
            'a reviewed headline is missing')
    rows = json.loads((public / 'api/proofs.json').read_text())['proofs']
    results = {r['id']: r['last_result'] for r in rows if r['reproduced'] is True}
    held, staked = results['P_staking_vvv'], results['P_svvv']
    price = results['P_price']
    when = datetime.fromtimestamp(results['P16_pin_ts'], timezone.utc)
    require(when.date().isoformat() == '2026-12-17' and round(price, 2) == 26.25, 'price basis')
    require(round(held / 1e6, 1) == 33.7 and round(staked / 1e6, 1) == 32.4
            and round(held * price / 1e6) == 885 and round(staked * price / 1e6) != 885,
            'contract balance includes more than stake')
    require(results['P_safe_threshold'] == 4 and str(results['P_owners_0']).count('0x') == 6
            and results['P_unstake_cooldown'] == 7 * 86400, 'control or cooldown')
    require(round(results['P_bb_venice_lp_pct']) == 97, 'pool fee assumption')

    with (public / 'data/buyback-replay.csv').open() as f:
        samples = list(csv.DictReader(f))
    days = {f'2026-12-{n}' for n in (15, 16, 17, 18, 20, 21)}
    def scenario(size, phase):
        selected = [r for r in samples if (r['clip'], r['lag'], r['phase']) == (size, '1', str(phase))]
        require(len(selected) == 6 and {r['day'] for r in selected} == days, 'incomplete replay')
        def total(key):
            return sum(float(r[key]) for r in selected)
        usd = total('usd')
        require(round(usd, 2) == 222111.99 and total('n') == 55505, 'fixed swap budget')
        scale = (996252.755001 * 365 / 30) / usd
        tokens, gas, fees = (total(k) * scale for k in ('extra_burn_usd', 'gas', 'lp'))
        value = tokens + gas - fees
        require(abs(value - total('net') * scale) < .01, 'double count or sign error')
        wait = sum(float(r['wait_min']) * float(r['usd']) for r in selected) / usd
        if size == '1000' and phase == 0:
            require([round(n) for n in (tokens, gas, fees, value)] == [155009, 8595, 100822, 62782],
                    'extra tokens, old gas, forgone fees, modeled net value')
            require(round(total('batch_vvv') - total('bot_vvv'), 2) == 108.22, 'token change')
        return value, value / scale, wait, tokens - fees
    cases = [scenario('1000', i) for i in range(10)]
    gains = [c[0] for c in cases]
    require(gains[0] == max(gains) and [round(x) for x in (min(gains), median(gains), max(gains))]
            == [51963, 57825, 62782], 'replay timing range or ordering')
    before_gas = [c[3] for c in cases]
    require([round(min(before_gas)), round(max(before_gas)), round(before_gas[0])] ==
            [43367, 54187, 54187], 'value after forgone pool fees, before gas')
    for placement in ('burn-bot.html', 'buyback-lab.html', 'issues/TRS-1.md'):
        require(f'${before_gas[0]:,.0f}' in (public / placement).read_text(),
                f'missing value before gas in {placement}')
    # Independently price the 10 bp deduction on the VVV delivered by each batch.
    with (public / 'data/batch-fee.csv').open() as f:
        batch_rows = list(csv.DictReader(f))
    keyed = {(r['order_usdc'], int(r['first_order_pct'])): r for r in batch_rows}
    require(len(keyed) == len(batch_rows) == 20, 'batch fee scenarios')
    for size, limits in [('500', (48, 51)), ('1000', (40, 51))]:
        paid = []
        for phase in range(10):
            base, _, _, before = scenario(size, phase)
            r = keyed[size, 100 - phase * 10]
            budget = 996252.755001 * 365 / 30
            fee = budget * (1 - 8.721729036831476 / 10000) / 1000
            require(r['lag_minutes'] == '1' and abs(float(r['annual_budget_usd']) - budget) < .01
                    and abs(float(r['net_without_partner_usd']) - base) < .01
                    and abs(float(r['extra_vvv_value_usd']) - float(r['lost_lp_usd']) - before) < .01
                    and abs(float(r['assumed_gas_savings_usd']) - (base - before)) < .01
                    and abs(float(r['partner_10bp_usd']) - fee) < .01
                    and abs(float(r['net_with_partner_usd']) - (base - fee)) < .01,
                    'reconcile fee charged on full output exactly once')
            paid.append(base - fee)
        require((round(min(paid) / 1000), round(max(paid) / 1000)) == limits,
                'partner fee timing range')
    require([round(min(paid)), round(max(paid))] == [39852, 50672], 'paid $1,000 range')
    for placement in ('index.html', 'burn-bot.html', 'buyback-lab.html', 'issues/TRS-1.md'):
        text = (public / placement).read_text()
        require('$40k–$51k' in text and '$52k–$63k' in text and '0.10%' in text,
                f'missing fee comparison in {placement}')
    pilot = scenario('500', 0)
    require(round(cases[0][1] - pilot[1], 2) == 1.79 and round(pilot[2], 1) == 10.7
            and round(cases[0][2], 1) == 20.4, 'pilot comparison')
    with (public / 'data/monthly-daily.csv').open() as f:
        month = list(csv.DictReader(f))
    require(len(month)==3600, '30 days of four batch sizes, ten starts and three delay policies')
    dates = {datetime.fromtimestamp(1795305600+i*86400, timezone.utc).date().isoformat() for i in range(30)}
    values = []
    for phase in range(10):
        sample = [r for r in month if (r['size'],r['lag'],r['pause'],r['phase'])==('1000','1','0',str(phase))]
        require(len(sample)==30 and {r['day'] for r in sample}==dates, 'missing or duplicated day')
        def summed(key):
            return sum(float(r[key]) for r in sample)
        require(summed('buys')==251773 and round(summed('usd'),6)==996252.755001, 'matched buyback spend')
        require(all(abs(float(r['net'])-float(r['extra_usd'])+float(r['lp'])-float(r['gas']))<1e-6 for r in sample),
                'count extra tokens, gas and lost pool income once')
        values.append(summed('net')*365/30)
        if phase==0:
            require([round(summed(k),2) for k in ('bot_vvv','model_vvv','extra_usd','lp','gas','net')]==
                    [40093.89,40444.84,8694.58,4288.82,693.42,5099.19], '30-day order or fee amounts changed')
            require(summed('batches')==1011 and summed('alternate_usd')==4000, 'check Dec 19 fallback')
            week = [r for r in sample if r['day']>='2026-12-15']
            def annual_week(k):
                return sum(float(r[k]) for r in week)*summed('usd')*365/30/sum(float(r['usd']) for r in week)
            require([round(annual_week(k)) for k in ('extra_usd','lp','gas','net')]==
                    [155224,100691,8642,63175], 'check high-fee week using the same budget')
    require([round(x) for x in (min(values),median(values),max(values))]==[58516,59893,62040] and
            max(values)==values[0], 'check all ten monthly starting thresholds')
    for placement in ('index.html','burn-bot.html','buyback-lab.html','issues/TRS-1.md'):
        text=(public/placement).read_text()
        require('350.95' in text and '$58,516–$62,040' in text, 'missing monthly comparison in '+placement)
    # Hold the clock and USDC constant. Changing the fee must reprice both the bot and its LP income.
    with (public / 'data/fee-daily.csv').open() as f:
        costs = list(csv.DictReader(f))
    require(len(costs)==3*len(month), 'incomplete fee windows')
    reference = {(x['day'],x['size'],x['lag'],x['pause'],x['phase']): x for x in month}
    for fee in ('30','history','86'):
        rows = [r for r in costs if r['fee']==fee]
        ids = {(x['day'],x['size'],x['lag'],x['pause'],x['phase']): x for x in rows}
        require(len(rows)==len(ids) and ids.keys()==reference.keys(), 'different orders in fee runs')
        for k,r in ids.items():
            prior = reference[k]
            fields = ('usd','gas','partner','model_vvv') + (('bot_vvv','lp','net') if fee=='history' else ())
            require(all(abs(float(prior[x])-float(r[x]))<1e-6 for x in fields), 'inconsistent baseline')
            require(abs(float(r['net'])-float(r['extra_usd'])+float(r['lp'])-float(r['gas']))<1e-6,
                    'fee accounting')
        sample = [r for r in rows if (r['size'],r['lag'],r['pause'])==('1000','1','0')]
        def annual_cost(field, phase=0):
            return sum(float(r[field]) for r in sample if r['phase']==str(phase))*365/30
        expected = {'30':[87987,34902,61521,49411], 'history':[105784,52181,62040,49930],
                    '86':[155516,100054,63899,51788]}
        require([round(annual_cost(k)) for k in ('extra_usd','lp','net')] +
                [round(annual_cost('net')-annual_cost('partner'))]==expected[fee], 'recheck fee table')
        if fee=='86':
            net = [annual_cost('net',i) for i in range(10)]
            gross = [annual_cost('extra_usd',i) for i in range(10)]
            require([round(x) for x in (min(net),median(net),max(net),min(gross),max(gross))]==
                    [60379,61753,63899,151995,155516], 'recheck current fee range')
    for placement in ('index.html','burn-bot.html','buyback-lab.html'):
        text=(public/placement).read_text()
        require('$152k–$156k' in text and '0.86%' in text, 'missing constant fee scenario in '+placement)
    # Verify both sides of the break-even boundary before placing the $1,000 decision on the page.
    budget=996252.755001 * 365 / 30
    with (public/'data/pilot-costs.csv').open() as f:
        costs = [r for r in csv.DictReader(f) if (r['pool_bp'],r['size'],r['lag'])==('86','1000','1')]
    pool_cost={i:annual_cost("lp",i) for i in range(10)}
    for scenario, fee, bounds in [('base','0',(51942,55462)),('base','10',(39831,43352)),
                                 ('plus25bp','0',(21639,25159)),('plus50bp','0',(-8664,-5143))]:
        cases = {int(r['phase']): r for r in costs if (r['scenario'],r['partner_bp'])==(scenario,fee)}
        require(len(cases)==10,'missing order timings')
        vals = []
        for i in range(10):
            row=cases[i]
            units=budget*(1-8.721729036831476/1e4)
            shock=budget*{'base':0,'plus25bp':.0025,'plus50bp':.005}[scenario]
            expected=gross[i]-pool_cost[i]-shock-(units-shock)*int(fee)/1e4
            require(abs(expected-float(row['difference_no_gas_yr']))<.01,'pilot fee or gas double count')
            vals.append(expected)
        require((round(min(vals)),round(max(vals)))==bounds,f'pilot result changed for {scenario} at {fee} bp: {min(vals)} to {max(vals)}')
    for size, limits in [(500,(-316,-260)),(1000,(-335,-209))]:
        with (public/f'data/missed-{size}.csv').open() as f:
            misses=[r for r in csv.DictReader(f) if r['every']=='50']
        require({int(r['offset']) for r in misses}==set(range(50)) and len(misses)==50,'missed orders')
        require(all(abs(float(r['idle_usdc'])+float(r['spent_usdc'])-996252.755001)<1e-6 for r in misses),
                'unfilled principal stays in USDC')
        changes=[float(r['vvv_received'])-float(r['bot_vvv']) for r in misses]
        require((round(min(changes)),round(max(changes)))==limits,'token effect of missed orders')
    # Compare like periods in dollars. Sales are a separate assumption from vesting.
    require(all(results[key] for key in ('P_sup1_x_terms', 'P_sup1_x_lock', 'P_sup1_x_6k')),
            'check the published Series A terms and approximate start')
    grant, full = 1_500_000 / 1095, 6_500_000 / 1095
    require(round(grant) == 1370 and round(full) == 5936 and
            abs(results['P_sup1_daily'] - full) < .01, 'grant and full-exercise schedule')
    unit_price = round(price, 2)
    release, offset = full * unit_price * 30, 1_310_000
    require(round(grant * unit_price * 30 / 1e6, 2) == 1.08 and
            round(offset / release * 100) == 28 and round(full * 30) == 178082,
            'check grant-only value and sell share matching the burn budget')
    with (public / 'data/liquidity-markets.csv').open() as stream:
        coin = [float(r['bid_usd']) for r in csv.DictReader(stream)
                if r['venue'] == 'Coinbase' and float(r['band_pct']) == 2]
    require(len(coin) == 1 and round(1_000_000 - coin[0]) == 628342, 'Coinbase depth gap')
    for placement in ('index.html', 'playbook-2027.html', 'issues/SUP-1.md'):
        section = (public / placement).read_text()
        for value in (release, offset, release - offset):
            require(f'${value / 30_000:.0f}k' in section and f'${value / 1e6:.2f}m' in section,
                    f'check daily and 30-day values in {placement}')
        require('28%' in section and '1,370' in section and '5,936' in section,
                f'missing exercise or sales condition in {placement}')
    with (public / 'data/liquidity-scenarios.csv').open() as f:
        sales = {r['block']: r for r in csv.DictReader(f) if r['scenario'] == 'week_80'}
    for block, expected in [('73749502', (5.36, .47)), ('71817296', (7.90, 8.56))]:
        sale = sales[block]
        units = float(sale['vvv'])
        require(round(units) == 33242 and all(float(sale[k]) == 0 for k in
                ('unfilled', 'aero_unfilled_at_20pct')), 'sale size or unfilled quantity')
        discounts = tuple(round(100 * (1 - float(sale[usd]) / (units * float(sale[mid]))), 2)
                          for usd, mid in [('coinbase_gross_usd', 'coinbase_mid'), ('aero_usd', 'aero_mid')])
        require(discounts == expected, 'venue discounts must use each venue’s own starting mid')
    print('Reviewed headlines match. Reconciled holdings, stake, replay, pilot and venue discounts.')


if __name__ == '__main__':
    verify_desk(Path(__file__).resolve().parent)
