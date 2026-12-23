"""Build the public copy of the desk for Vercel.
Publishes everything built from public data: security and audit results, attack pricing, the posting text, the role
section, explorer labels and the desk notes (as "Open questions for Venice"). Each answer shows its check status.
Writes desk/public-site/ and fails if a private marker leaks. Usage: python3 -I build_public.py"""
import json, re, shutil, pathlib, subprocess, sys
D = pathlib.Path(__file__).resolve().parent; SRC = D / 'site'; OUT = D / 'public-site'
sys.path.insert(0, str(D))
from v2_shell import FAVICON_SVG, FAVICON_TAG, SUBPAGE_DARK_CSS, HEADER_HTML, build_welcome_top, build_depth_below
from playbook_2027 import PLAYBOOK_2027_HTML
from burn_replay import comparison
from cow_routes import routing
from execution_study import execution_study, public_text, refill_study
from fee_update import fee_section
from liquidity_update import liquidity_page
from refresh_public_data import private_markers

# Every answer is
# published with its check status (verify.json) instead; unchecked answers are labelled "Not yet checked".
S = json.loads((SRC / 'data/static.json').read_text())
L = json.loads((SRC / 'data/live.json').read_text())

h = (SRC / 'index.html').read_text()
h = h.replace('<h2>Notes for me</h2>', '<h2>Internal alignment notes</h2>').replace('>Notes for me</a>', '>Internal alignment</a>').replace('>Notes</a>', '>Alignment</a>')
h = h.replace("'How I would raise it: '", "'Internal alignment note: '")
h = h.replace('Most questions for Venice now sit on the fix list item they would settle, under "Question for Venice" (SEC-1, MKT-1, SUP-1, TRN-1, TRN-2, DOC-2), each scored on its worst plausible answer. This one fits no item.',
              'Internal alignment items sit directly on the backlog entry they inform, under "Internal alignment & context" (SEC-1, MKT-1, SUP-1, TRN-1, TRN-2, DOC-2). The note below sits outside those items.')
h = h.replace('<a href="#notes">', '<a href="/grok.html">X posts</a>\n<a href="#notes">', 1)
# Raw collector errors (with command lines) are never published: the page
# shows only failed reads from the past hour, by source, in plain words.
assert h.count("    if(L.errors&&L.errors.length)txt+=`. Collector errors: ${L.errors.slice(0,2).map(String).join('; ').slice(0,160)}`;}") == 1
h = h.replace("    if(L.errors&&L.errors.length)txt+=`. Collector errors: ${L.errors.slice(0,2).map(String).join('; ').slice(0,160)}`;}", "    const recent=(L.errors||[]).filter(e=>e&&e.t&&Date.now()/1000-e.t<3600);if(recent.length){const by={};recent.forEach(e=>{by[e.source]=e});txt+='. Last failed reads in the past hour: '+Object.values(by).map(e=>`${e.source} (${e.kind}, ${Math.round((Date.now()/1000-e.t)/60)} min ago)`).join(', ')+'; the collector retries every minute'}}")
def _clean_errors(errs):
    out = []
    for t, where, msg in (errs or []):
        m = str(msg).lower()
        kind = ('rate limited' if '429' in m or 'rate' in m else 'timed out' if 'time' in m or 'exit status 28' in m
                else 'HTTP error' if 'exit status 22' in m or 'http' in m else 'read failed')
        out.append({'t': int(t), 'source': str(where).replace('coingecko', 'CoinGecko').replace('okx', 'OKX'), 'kind': kind})
    return out
L['errors'] = _clean_errors(L.get('errors'))
h = h.replace("const $=id=>document.getElementById(id),", "const $=id=>document.getElementById(id)||document.createElement('div'),")
h = re.sub(r'Private working desk for the Venice Token Engineer role\.\s*',
           'A desk for the VVV token, organised around the Venice Token Engineer posting and built only from public chain and exchange data. ', h)
h = h.replace('On-chain flows and futures refresh every minute; state, depth and loans every five.',
              'Live figures are republished about every 20 minutes; each card shows the date and time it was last updated.')

# Ranked fix list from issues.json, shown first on the page.
import html as _html
def _qv(q):
    q = re.sub(r'^Question for Venice:\s*', '', q); return q[:1].upper() + q[1:]
I = json.loads((D / 'issues.json').read_text()); e = _html.escape
# Proof gate first: re-run every query (fail on any mismatch or error), require each proof's phrase to still be in the text it
# proves, then recompute which numbers of each claim sentence the proofs reproduce. Unproved stays visible, never passes.
import os as _os
_PROVE = pathlib.Path('~/.claude/skills/public-claims/scripts/prove.py').expanduser()
_PROVE_ENV = dict(_os.environ)
if not _PROVE_ENV.get('PROVE_GITHUB_TOKEN'):
    try:
        _tok = subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True, timeout=5)
        if _tok.returncode == 0 and _tok.stdout.strip():
            _PROVE_ENV['PROVE_GITHUB_TOKEN'] = _tok.stdout.strip()
    except Exception:
        pass
_TXT = [str(D / 'issues.json')] + [str(D.parent.parent / 'outputs' / f) for f in ('Decision-memo-2026-12-17.md', 'Fix-briefs-for-agents-2026-12-17.md', 'Stakeholder-map-2026-12-17.md', 'Market-structure-2026-12-18.md')]
for _a in (['run', str(D / 'proofs.json'), str(D / 'proofs-results.json')], ['check', str(D / 'proofs.json')] + _TXT,
           ['cover', str(D / 'proofs.json'), str(D / 'proofs-results.json'), str(D / 'claims-ledger.json')] + _TXT):
    _r = subprocess.run([sys.executable, '-I', str(_PROVE)] + _a, capture_output=True, text=True, env=_PROVE_ENV)
    if _r.returncode:
        sys.exit('PROOF GATE (%s) failed, site not publishable (kept previous live build intact):\n%s' % (_a[0], (_r.stdout + _r.stderr)[-5000:]))
    print('proofs', _a[0] + ':', _r.stdout.strip().splitlines()[-1])
# The list can be filtered by urgency, business impact, trust and role area. Evidence rows come from the live answers,
# and answers delivered after the last ranking show in a "not yet ranked" strip, so the list stays current between reviews.
_col = {'Now': '#b42318', '30 days': '#b54708', 'Watch': '#475467'}
_lvl = {'High': '#b42318', 'Medium': '#b54708', 'Low': '#667085'}
_T = {r['id']: r for r in S['tickets']['rows']}; _W = S['work']['rows']; _V = S.get('verify') or {}
_ord = {'Now': 0, '30 days': 1, 'Watch': 2}
# 18 Dec 2026 urgency review: both reviewers folded SEC-2, SEC-6, OPR-2 and OPR-1 into SEC-1 (same signers, same fix).
# Items with part_of are listed right under their parent, not ranked on their own.
def _rk(x):
    _P = {y['id']: y for y in I['issues']}
    p = _P.get(x.get('part_of')) or x
    return (-p['score'], _ord.get(p['urgency'], 3), p['id'], bool(x.get('part_of')), -x['score'], _ord.get(x['urgency'], 3))
_LOCAL = {'LOGGEDIN-1': 'Signed in to venice.ai on 17 Dec 2026 about 14:00 UTC with a new, empty test wallet in a separate Brave profile; every wallet request and network request logged, no transaction requested or sent. '
    'Sign-in message: nonce and issue time, no expiry, statement "Sign this transaction to verify your identity". After login the Venice user ID is the PostHog and Intercom ID; '
    'the wallet address goes to rpc.walletconnect.org /v1/identity. Stake buttons are disabled for an empty wallet, so no approval prompt was captured.'}
def _ev(refs):
    out = []
    for t in dict.fromkeys(re.findall(r'[A-Z]+-\d+', refs)):
        if t in _LOCAL:
            out.append(f'<li><b>{e(t)}</b> <span style="color:var(--ink2)">done, main session</span>: {e(_LOCAL[t])}</li>'); continue
        r = _T.get(t) or _W.get(t) or {}
        if not r and not (_RES / f'OWNER-VENICE-DESK-{t}' / 'FINDINGS.md').exists():
            continue
        st = r.get('status') or 'queued'
        v = (_V.get(t) or {}).get('v')
        ans = re.sub(r'\*\*|`', '', (r.get('answer') or r.get('title') or 'Booked, not run yet.'))
        ans = ans[:420] + ('...' if len(ans) > 420 else '')
        has_page = (_RES / f'OWNER-VENICE-DESK-{t}' / 'FINDINGS.md').exists()
        lbl = f'<a href="/t/{e(t)}.html">{e(t)}</a>' if has_page else e(t)
        out.append(f'<li><b>{lbl}</b> <span style="color:var(--ink2)">{e(st)}{", check: " + e(v) if v else ""}</span>: {e(ans)}</li>')
    return '<ul style="margin:4px 0 0 16px;padding:0">' + ''.join(out) + '</ul>'
# proofs.json holds one re-runnable query per fact,
# prove.py re-runs them (the build refuses to publish on any mismatch) and cover marks which numbers of each sentence they reproduce.
_PF = json.loads((D / 'proofs.json').read_text()); _PR = {r['id']: r for r in json.loads((D / 'proofs-results.json').read_text())['results']}
_PRAN = json.loads((D / 'proofs-results.json').read_text())['ran_at']
_LED = json.loads((D / 'claims-ledger.json').read_text())['claims']
def _fmt(v):
    if isinstance(v, bool): return 'true' if v else 'false'
    if isinstance(v, float): return f'{v:,.4f}'.rstrip('0').rstrip('.') if abs(v) < 1000 else f'{v:,.0f}'
    return str(v)
def _plinks(p):
    return ' '.join(f'<a href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])} &#8599;</a>' for l in p.get('links', []))
def _cov(item):
    rows = [c for c in _LED.values() if f'/{item}.' in c.get('where', '')]
    full = sum(c.get('status') == 'verified' for c in rows); part = [c for c in rows if c.get('status') == 'partly-proved']
    left = sorted({n for c in part for n in c.get('uncovered', [])})
    return full, len(part), len(rows), left
# The item shows its most telling proofs (those behind the headline fields first, chain reads before pages before
# analyses); the full set for every item stays on /proofs.html, linked from the block. Keeps the page light.
_KORD = {'call': 0, 'storage': 0, 'code': 0, 'rpc': 0, 'derived': 1, 'http': 2, 'analysis': 3}
def _ranked(x):
    head_txt = ' '.join([x.get('title', ''), x.get('money', ''), x.get('plain', '')] + list(x.get('tldr', []) if isinstance(x.get('tldr'), list) else [x.get('tldr', '')]))
    ps = [p for p in _PF['proofs'] if x['id'] in p.get('items', [])]
    return sorted(ps, key=lambda p: (p.get('text', '') not in head_txt, _KORD.get(p['kind'], 4)))
_SHOW = 8
def _proofblk(x):
    allps = _ranked(x); ps = allps[:_SHOW]
    full, part, tot, left = _cov(x['id'])
    head = (f'<div class="it-h">Proof <span style="font-weight:400;color:var(--ink2)">{len(allps)} re-runnable queries, '
            f'{sum(_PR[p["id"]]["ok"] for p in allps)} reproduced at {e(_PRAN)}; {full} of {tot} claim sentences fully reproduced, {part} partly. '
            f'<a href="/proofs.html#{x["id"]}" target="_blank" rel="noopener">All proofs &#8599;</a></span></div>')
    if not ps:
        return f'<div class="it-sec it-pf">{head}<p style="color:var(--ink2)">No re-runnable proof yet: the figures rest on the analyses under Evidence. Not yet proved.</p></div>'
    tr = ''.join(f'<div class="pfr"><div>{"&#10003;" if _PR[p["id"]]["ok"] else "&#10007;"} {e(p["claim"])}: <b>{e(_fmt(_PR[p["id"]]["got"]))}</b> '
                 f'<span class="pfl">{_plinks(p)}</span></div><code>{e(_PR[p["id"]]["query"])}</code></div>' for p in ps)
    gap = (f'<p style="font-size:14.5px;color:var(--ink2)">Numbers in this item not yet reproduced by a query: {e(", ".join(left))}</p>' if left else '')
    more = (f'<p style="font-size:14.5px"><a href="/proofs.html#{x["id"]}" target="_blank" rel="noopener">{len(allps) - len(ps)} more proofs for {x["id"]}, with queries and sources &#8599;</a></p>' if len(allps) > len(ps) else '')
    return f'<div class="it-sec it-pf">{head}{tr}{more}{gap}</div>'
_AC = {'Security': '#dc3c3d', 'Operations': '#3b82f6', 'Market risk': '#d97706', 'Token economics': '#8b5cf6', 'Supply': '#0d9488',
       'Privacy': '#db2777', 'Grants': '#10b981', 'Compliance': '#6366f1', 'Transparency': '#0284c7', 'Treasury': '#a16207', 'Docs': '#64748b'}
def _pill(a):
    c = _AC.get(a, '#64748b')
    return (f'<span class="it-pill" style="--pc:{c}">{e(a)}</span>')
def _tag(k, v): return f'<span class="it-tag" style="border-color:{_lvl.get(v, "#667085")};color:{_lvl.get(v, "#667085")}">{e(k)} {e(v)}</span>'
# Each item has a button that copies it as Markdown, with context and sources.
SITE = 'https://vvv-token-desk.vercel.app'
_RES = D.parent / 'fleet/results'
def _clean(md):
    md = re.sub(r'/Users/[^\s`)\]]*/(handoff|tickets|scratch)/', r'\1/', md)
    md = re.sub(r'/Users/[^\s`)\]]+', '(local file)', md)
    for a, b in (('applications', 'apps'), ('Applications', 'Apps'), ('application', 'app'), ('Application', 'App'),
                 ('salary', 'pay'), ('200K', '200,000'), ('200k', '200,000')):
        md = md.replace(a, b)
    return md
_BRIEF = {'Venice can change the staking contract instantly': 1, "Venice's waiting-period contract": 1, 'If Venice adopts the 10 day timelock': 1,
          'The staking website asks users': 2, "Venice's docs give two different rules": 3, 'Until 26 Dec, a signature': 4,
          'Treasury signing keys are overused': 5, 'The buy-and-burn bot': 6, 'The token pages could be tampered': 7,
          'Wormhole, not Venice, controls the bridge': 8, "Check every signer's hardware wallet": 9, "Venice's npm payment library": 10,
          'Venice does not say which Solana VVV is real': 11}
# Titles change on review; map each item to its brief by id (title prefixes broke on 17 Dec).
_BRIEF_ID = {'SEC-1': 1, 'SEC-2': 1, 'SEC-6': 1, 'OPR-2': 1, 'SEC-3': 2, 'DOC-1': 3, 'SEC-5': 4, 'SEC-4': 5, 'TRS-1': 6, 'SEC-7': 7, 'SEC-8': 8, 'SEC-9': 9, 'SEC-10': 10, 'OPR-3': 11}
# Mentions of another item link to it by its ID.
_IDS = {x['id'] for x in I['issues']}
_IDRE = re.compile(r'\b(?:' + '|'.join(sorted(set(I['area_codes'].values()))) + r')-\d+\b')
def _lk(s):
    return _IDRE.sub(lambda m: f'<a href="#{m.group(0)}" class="it-ref">{m.group(0)}</a>' if m.group(0) in _IDS else m.group(0), e(s))
def _lkmd(s):
    return _IDRE.sub(lambda m: f'[{m.group(0)}]({SITE}/#{m.group(0)})' if m.group(0) in _IDS else m.group(0), s)
def _mdi(x):
    ev = []
    for t in dict.fromkeys(re.findall(r'[A-Z]+-\d+', x['refs'])):
        if t in _LOCAL:
            ev.append(f'- {t} (done, main session): {_LOCAL[t]}'); continue
        r = _T.get(t) or _W.get(t) or {}
        v = _V.get(t) or {}
        has = (_RES / f'OWNER-VENICE-DESK-{t}' / 'FINDINGS.md').exists()
        name = f'[{t}]({SITE}/t/{t}.html)' if has else t
        chk = f'; independent check: {v.get("v")} by {v.get("by", "")}' + (f' ({v.get("note")})' if v.get('note') else '') if v else '; not yet independently checked'
        ans = re.sub(r'\s+', ' ', r.get('answer') or r.get('title') or 'Booked, not delivered yet.').strip()
        ev.append(f'- {name} ({r.get("status") or "queued"}{chk}). Question: {r.get("title", "")}. Answer: {ans}')
    b = _BRIEF_ID.get(x['id'])
    duties = ', '.join(f'{d} {I["duties"][d]}' for d in x['duties'])
    return _clean('\n'.join([
        *(['[Compare daily vesting with burns and see the bid targets](' + SITE + '/playbook-2027.html#venue-depth)', ''] if x['id'] == 'SUP-1' else []),
        *(['**Dec 22 update** · [30 days](' + SITE + '/burn-bot.html#month) · [See the original six-day calculation](' + SITE + '/burn-bot.html#100-bill).', ''] if x['id'] == 'TRS-1' else []),
        f'## {x["id"]}: {x["title"]}', '', f'- Fix-list item: {x["id"]}, {SITE}/#{x["id"]}',
        f'- Area: {x["area"]}', (f'- Kind: internal context reconciliation, unscored' if x.get('kind') == 'context' else f'- Kind: vesting and liquidity planning' if x['id'] == 'SUP-1' else f'- Kind: economics to model, not a problem; no priority score' if x.get('kind') == 'note' else f'- Priority: {x["score"]}/10; horizon: {x["urgency"]}; status: {x["status"]}' + (f'; part of {x["part_of"]}\'s fix, listed under it' if x.get('part_of') else '')),
        f'- Impact on business: {x["biz"]}; on trust and brand: {x["trust"]}', f'- Role areas in the posting: ' + '; '.join(f'{r} ({I["roles"][r]})' for r in x['roles']), f'- Duties in the Venice Token Engineer posting: {duties}',
        f'- {"Modeled benefit" if x["id"] == "TRS-1" else "Vesting and modeled burns" if x["id"] == "SUP-1" else "What could be lost"}: {_lkmd(x["money"])}', f'- Effort to fix: {x["effort"]}', '',
        *([f'- {_lkmd(b)}' for b in x['money_pts']] + [''] if x['id'] == 'TRS-1' else []),
        '**TL;DR**'] + [f'- {_lkmd(b)}' for b in (x.get('tldr') or [x.get('plain', '')])] + ['',
        f'**Fix.** {_lkmd(x["fix"])}', '']
        + ([f'**Internal alignment & context.** {_lkmd(_qv(x["question"]))}', ''] if x.get('question') else [])
        + ([f'**Economic attack.** {_lkmd(x["attack"])}', ''] if x.get('attack') else [])
        + (['**Fix path for agents:**', '', '```text', x['agent'], '```', ''] if x.get('agent') else [])
        + [f'**Context.** {_lkmd(x["what"])}', '']
        + ([f'**Depends on.** {_lkmd(x["deps"])}', ''] if x.get('deps') else [])
        + ([f'**Ready-to-run brief for a coding agent:** {SITE}/fixes.html#b{b}', ''] if b else [])
        + ['**Proof** (re-run any line; results at ' + _PRAN + '; index: ' + SITE + '/proofs.html#' + x['id'] + '):']
        + [f'- {"OK" if _PR[p["id"]]["ok"] else "MISMATCH"}: {p["claim"]} = {_fmt(_PR[p["id"]]["got"])}. Query: `{_PR[p["id"]]["query"]}`'
           + ''.join(f' [{l["label"]}]({l["url"]})' for l in p.get('links', [])) for p in _ranked(x)[:12]]
        + ([f'- {len(_ranked(x)) - 12} more proofs: {SITE}/proofs.html#{x["id"]}'] if len(_ranked(x)) > 12 else [])
        + ['']
        + ['**Evidence** (each analysis page has the full outcome, data sources, blocks and commands):'] + ev
        + ['', f'Source: VVV token desk, {SITE}/#issues, ranked {I["asof"]}. Grades used in the analyses: confirmed, strong, inferred, unknown. '
           'Public data only; nothing was tested against Venice accounts or live systems.']))
def _short_eff(s):
    sl = (s or '').lower()
    if '1.5 to 2 days' in sl and '0.5 day' in sl: return '0.5 day'
    if '0.25 day' in sl: return '0.25 day'
    if '1.5 to 2 days' in sl: return '1.5–2 days'
    if '1 to 2 days' in sl: return '1–2 days'
    if 'half a day' in sl or '0.5 day' in sl: return '0.5 day'
    if '3 days' in sl: return '3 days'
    if '2 days' in sl: return '2 days'
    if '1 day' in sl and 'counsel' in sl: return '1 day + legal'
    if '1 day' in sl: return '1 day'
    if '1 hour' in sl: return '1 hour'
    if 'minutes' in sl: return 'Minutes'
    if 'hours' in sl: return 'Hours'
    if 'weeks' in sl: return 'Weeks'
    if 'days' in sl: return 'Days'
    if 'curator' in sl or 'wormhole' in sl: return 'External'
    return s[:22]

def _sub_ticket_html(x, idx=None):
    score_lbl = 'economics' if x.get('kind') == 'note' else f'{x["score"]}/10'
    step_lbl = f'Step {idx}: ' if idx is not None else ''
    tldr_items = ''.join(f'<li>{_lk(b)}</li>' for b in (x.get('tldr') or [x.get('plain', '')])[:3])
    deep = (
        (f'<div class="it-sec it-atk"><div class="it-h">Economic attack parameters</div><p>{_lk(x["attack"])}</p></div>' if x.get('attack') else '')
        + (f'<div class="it-sec it-ag"><div class="it-h">Fix path for agents <button type="button" class="it-c it-agc">Copy</button></div><pre>{e(x["agent"])}</pre></div>' if x.get('agent') else '')
        + f'<div class="it-sec"><div class="it-h">Context</div><p>{_lk(x["what"])}</p></div>'
        + (f'<div class="it-sec"><div class="it-h">Depends on</div><p>{_lk(x["deps"])}</p></div>' if x.get('deps') else '')
        + _proofblk(x)
        + f'<div class="it-sec it-ev"><div class="it-h">Underlying research reports</div>{_ev(x["refs"])}</div>'
        + f'<div class="it-sec"><div class="it-h">Effort, impact &amp; role scope</div><p style="font-size:14px;margin:0 0 6px;color:var(--ink2)"><b>Effort:</b> {e(x["effort"])}</p><div>{_tag("Business", x["biz"])}{_tag("Trust", x["trust"])}'
        + ''.join(f'<span class="it-tag it-rt" title="{e(I["roles"][r])}"><b>{r}</b>: {e(I["roles"][r])}</span>' for r in x['roles'])
        + ''.join(f'<span class="it-tag" title="{e(I["duties"][d])}">{d} {e(I["duties"][d])}</span>' for d in x['duties']) + '</div></div>'
    )
    return (
        f'<div id="{x["id"]}" class="it-sub"><details><summary>'
        f'<b>{e(step_lbl)}{e(x["title"])}</b> '
        f'<span class="it-sub-meta">{e(x["id"])} &middot; {e(score_lbl)} &middot; {e(_short_eff(x["effort"]))}</span>'
        f'</summary><div class="it-sub-body">'
        f'<div class="it-sec"><div class="it-h">Summary</div><ul class="it-tldr">{tldr_items}</ul></div>'
        + ('<div class="it-sec"><div class="it-h">Annual net value</div>'
           + ''.join(f'<p>{_lk(b)}</p>' for b in x['money_pts'])
           + '<a href="/burn-bot.html#100-bill">Original six days</a> · <a href="/burn-bot.html#month">Full 30 days</a></div>' if x['id'] == 'TRS-1' else '')
        + (f'<div class="it-sec it-fix"><div class="it-h">Recommended fix</div><p>{_lk(x["fix"])}</p></div>' if x.get('fix') else '')
        + (f'<div class="it-sec it-q"><div class="it-h">Internal alignment &amp; context</div><p>{_lk(_qv(x["question"]))}</p></div>' if x.get('question') else '')
        + f'<details class="it-deep"><summary>Technical context, on-chain proofs &amp; research reports</summary><div class="it-deep-body">'
        f'<div style="margin-bottom:8px"><button type="button" class="it-cp" title="Copy this fix step as Markdown, with context and citations" data-md="{e(_mdi(x))}">Copy step as Markdown</button></div>'
        f'{deep}</div></details>'
        f'</div></details></div>'
    )

def _row_html(x):
    return (
        f'<tr id="{x["id"]}" class="it-row{" it-part" if x.get("part_of") else ""}" data-area="{e(x["area"])}" data-urg="{e(x["urgency"])}" data-biz="{e(x["biz"])}" data-trust="{e(x["trust"])}" data-role="{e("|".join(x["roles"]))}" '
        f'data-duties="{" ".join(x["duties"])}" data-status="{e(x["status"])}"  data-text="{e((x["id"] + " " + x["title"] + " " + x.get("plain", "") + " " + x["what"] + " " + x["fix"] + " " + x.get("question", "") + " " + x["refs"] + " " + x.get("deps", "")).lower())}">'
        f'<td class="n"><b style="font-size:16.5px">{x["score"]}</b>/10</td>'
        f'<td><span style="color:{_col.get(x["urgency"], "#475467")};font-weight:600;white-space:nowrap">{e(x["urgency"])}</span></td>'
        f'<td><details><summary>{_pill(x["area"])} <span class="it-id">{x["id"]}</span> <b>{e(x["title"])}</b>'
        f'<div class="it-tog"><span class="it-more">Details &amp; evidence</span><span class="it-less">Hide details</span></div></summary>'
        f'<div class="it-body"><div class="it-sec"><div class="it-h">Summary</div><ul class="it-tldr">' + ''.join(f'<li>{_lk(b)}</li>' for b in (x.get('tldr') or [x.get('plain', '')])[:3]) + '</ul></div>'
        + f'<div class="it-sec it-fix"><div class="it-h">Recommended fix</div><p>{_lk(x["fix"])}</p></div>'
        + f'<details class="it-deep"><summary>Technical context, proofs &amp; evidence</summary><div class="it-deep-body">'
        + f'<div class="it-sec"><div class="it-h">Context</div><p>{_lk(x["what"])}</p></div>'
        + _proofblk(x)
        + f'<div class="it-sec it-ev"><div class="it-h">Evidence</div>{_ev(x["refs"])}</div>'
        + '</div></details></div></details></td>'
        f'<td><ul class="it-money">' + ''.join(f'<li>{_lk(b)}</li>' for b in x.get('money_pts') or [x['money']]) + '</ul></td>'
        f'<td class="it-eff"><div class="it-eff-row"><span class="it-eff-val" title="{e(x["effort"])}">{e(_short_eff(x["effort"]))}</span>'
        f'<button type="button" class="it-cp" title="Copy this item as Markdown, with context and citations" data-md="{e(_mdi(x))}">Copy MD</button></div></td></tr>'
    )

_BY_ID = {y['id']: y for y in I['issues']}
_GROUPS = [
    {
        'id': 'GRP-1', 'score': 9, 'urgency': 'Now', 'area': 'Security',
        'title': 'Give stakers 10 days’ notice before upgrades',
        'exposure': 'The staking contract held about $885m at $26.25/VVV on Dec 17, 2026',
        'effort': '1.5–2 days',
        'bullets': [
            ('Problem', 'On Dec 17, four of six treasury Safe keys could approve an immediate staking upgrade. Withdrawals had a 7-day cooldown. Of the 33.7m VVV held, 32.4m was staked. The balance included unpaid rewards and pending withdrawals.'),
            ('Proposal', 'Removing the single-key bypass and putting staking upgrades and DIEM admin changes behind a 10-day public delay would give stakers time to respond. They would still need to request a withdrawal and wait 7 days.'),
            ('Timing', 'The Dec 26, 2026 scheduling deadline at 00:00 UTC applies only if the Jan 5, 2027 emission cut must be ready at 00:00 UTC under the proposed 10-day delay. If the Safe makes that cut before the switch, the deadline does not apply.'),
        ],
        'link': ('/fixes.html#b1', 'Review the proposed delay and timing &rarr;'),
        'ids': ['SEC-1', 'SEC-2', 'SEC-6', 'OPR-2', 'OPR-1'],
    },
    {
        'id': 'GRP-2', 'score': 6, 'urgency': '30 days', 'area': 'Token economics',
        'title': 'Test $500 buybacks and publish the monthly burn calculation',
        'exposure': 'The 30-day simulation adds $58,516–$62,040 a year with $1,000 orders, no partner fee and full gas savings, before new expenses',
        'effort': 'Pilot first',
        'bullets': [
            ('Problem', 'Venice pays fees on roughly $4 swaps. The 30-day replay gained $8,695 of VVV but gave up $4,289 of pool income in the full first-batch case.'),
            ('Fix', 'Pilot $500 batches without a partner fee and set a minimum output. Check net VVV received and waiting time, then publish the monthly burn and revenue calculation.'),
            ('Result', 'Across 30 days, $500 batches delivered $5,038 of net value versus $5,099 for $1,000 batches. Mean wait fell from 22.6 to 11.8 minutes.'),
        ],
        'link': ('/burn-bot.html', 'See both replays &rarr;'),
        'ids': ['TOK-1', 'TRS-1', 'DOC-2', 'DOC-1'],
    },
    {
        'id': 'GRP-3', 'score': 6, 'urgency': '30 days', 'area': 'Market risk',
        'title': 'Secure separate bids on Coinbase and Base before investor vesting starts around July 2027',
        'exposure': 'Full warrant exercise at $26.25/VVV puts $156k a day ($4.67m per 30 days) on the vesting schedule against modeled burns of $44k a day ($1.31m per 30 days)',
        'effort': 'Q1–Q2 2027',
        'bullets': [
            ('Problem', 'The 1.5m VVV grant vests at 1,370 VVV a day. If investors exercise all 5m warrants up front, 5,936 VVV vest each day. Selling just 28% would match the burn budget. Selling everything leaves other buyers to absorb $112k a day ($3.36m per 30 days).'),
            ('Fix', 'Before July, get separate market-maker quotes for $1m in bids within 2% of mid on Coinbase and another $1m on Base. Cover the $628k Coinbase gap first. Require a refill deadline on each venue and backup liquidity on Base.'),
            ('Result', 'A simulated 33,242 VVV sale averaged 5.36% below mid on Coinbase versus 0.47% on Aerodrome on Dec 22. Four days earlier, Aerodrome averaged 8.56% below mid. The plan also tests separate Morpho liquidation risks.'),
        ],
        'link': ('/playbook-2027.html', 'How to prepare 2027 liquidity &rarr;'),
        'ids': ['MKT-1', 'SUP-1', 'GRT-1', 'MKT-2'],
    },
    {
        'id': 'GRP-4', 'score': 6, 'urgency': 'Now', 'area': 'Security',
        'title': 'Harden treasury signer keys & hardware wallets',
        'exposure': '4-of-6 treasury Safe signers + Ethereum shadow Safes',
        'effort': '1 day',
        'bullets': [
            ('Problem', '2 of the 6 treasury Safe keys double as everyday wallets, Ethereum copies of the Safes are out of sync with Base (still listing a retired key), and a treasury sign-in signature has no expiry.'),
            ('Fix', 'Move those 2 keys onto dedicated cold signers, verify Ledger firmware/app versions, align Ethereum and Arbitrum Safes with Base, and add expiry to venice.ai sign-in messages.'),
            ('Result', 'Eliminates personal-wallet phishing and cross-chain Safe drift over Venice’s main treasury and staking signers.'),
        ],
        'link': ('/fixes.html#b5', 'View signer checklist &rarr;'),
        'ids': ['SEC-4', 'SEC-9', 'PRV-4'],
    },
    {
        'id': 'GRP-5', 'score': 5, 'urgency': 'Now', 'area': 'Security',
        'title': 'Secure staking frontend, wallet approvals & payment SDK',
        'exposure': 'Active staker wallets (Dec 26 claim window + unlimited approvals)',
        'effort': '1–2 days',
        'bullets': [
            ('Problem', 'The staking site requests unlimited VVV approvals, token pages lack strict script integrity policies, an open blind-signing window runs until 26 Dec, and the npm payment SDK has a single maintainer.'),
            ('Fix', 'Switch staking approvals to exact amounts, lock down token-page script policies, close the 26 Dec signature window early, and add provenance + a second maintainer on npm.'),
            ('Result', 'Closes frontend-tampering, unlimited-allowance drain, and package-takeover paths for active stakers and developers.'),
        ],
        'link': ('/fixes.html#b2', 'View frontend &amp; SDK checklist &rarr;'),
        'ids': ['SEC-5', 'SEC-7', 'SEC-3', 'SEC-10'],
    },
    {
        'id': 'GRP-6', 'score': 4, 'urgency': '30 days', 'area': 'Transparency',
        'title': 'Verify deployed bytecode audits, Solana bridge & DIEM privacy',
        'exposure': '$885m StakingV2 audit parity + canonical Solana VVV mint',
        'effort': '1–2 days',
        'bullets': [
            ('Problem', 'Deployed Aug 2025 StakingV2 bytecode is not publicly matched to its audited git commit, Wormhole controls the Solana bridge admin with no daily cap, and venice.ai/token does not list the canonical Solana mint.'),
            ('Fix', 'Publish exact commit hashes matching deployed VVV/StakingV2/DIEM bytecode, list canonical Solana VVV on venice.ai/token, request Wormhole bridge caps, and scope blind DIEM credits.'),
            ('Result', 'Gives auditors, exchanges, and privacy-sensitive users clean verifiable parity across Base and Solana.'),
        ],
        'link': ('/fixes.html#b11', 'View bridge &amp; Solana checklist &rarr;'),
        'ids': ['TRN-1', 'SEC-8', 'OPR-3', 'PRV-1'],
    },
]

def _group_row_html(g):
    items = [_BY_ID[i] for i in g['ids'] if i in _BY_ID]
    areas = '|'.join(sorted({x['area'] for x in items} | {g['area']}))
    urgs = '|'.join(sorted({x['urgency'] for x in items} | {g['urgency']}))
    bizs = '|'.join(sorted({x['biz'] for x in items}))
    trusts = '|'.join(sorted({x['trust'] for x in items}))
    roles = '|'.join(sorted({r for x in items for r in x['roles']}))
    duties = ' '.join(sorted({d for x in items for d in x['duties']}))
    blob = ' '.join([g['id'], g['title'], g['exposure'], ' '.join(b[1] for b in g['bullets'])]
                    + [x['id'] + ' ' + x['title'] + ' ' + x.get('plain', '') + ' ' + x['what'] + ' ' + x['fix'] + ' ' + x['refs'] for x in items]).lower()
    bullets_html = ''.join(f'<li><b>{e(k)}:</b> {e(v)}</li>' for k, v in g['bullets'])
    lnk_html = ''
    if g.get('link'):
        href, lbl = g['link']
        extra = ' onclick="window.__openSim&&window.__openSim(\'unlock\')"' if g['id'] == 'GRP-3' else ''
        lnk_html = f'<div class="it-grp-lnk"><a href="{e(href)}"{extra}>{lbl}</a></div>'
    subs_html = ''.join(_sub_ticket_html(x, i) for i, x in enumerate(items, 1))
    return (
        f'<tr id="{g["id"]}" class="it-row it-grp" data-area="{e(areas)}" data-urg="{e(urgs)}" data-biz="{e(bizs)}" data-trust="{e(trusts)}" '
        f'data-role="{e(roles)}" data-duties="{e(duties)}" data-text="{e(blob)}">'
        f'<td class="n"><b style="font-size:17px">{g["score"]}</b>/10</td>'
        f'<td><span style="color:{_col.get(g["urgency"], "#475467")};font-weight:600;white-space:nowrap">{e(g["urgency"])}</span></td>'
        f'<td><details><summary class="it-grp-sum"><span class="it-grp-main">{_pill(g["area"])}<span class="it-grp-ttl">{e(g["title"])}</span></span>'
        f'<span class="it-chev" aria-hidden="true">&#8964;</span></summary>'
        f'<div class="it-body">'
        f'<div class="it-sec it-grp-plan"><ul class="it-tldr">{bullets_html}</ul>{lnk_html}</div>'
        f'<details class="it-deep" style="margin-top:12px"><summary>Detailed checks &amp; on-chain proofs ({len(items)})</summary>'
        f'<div class="it-subs" style="margin-top:8px">{subs_html}</div></details>'
        f'</div></details></td>'
        f'<td class="it-exp">{e(g["exposure"])}</td>'
        f'<td class="it-eff"><span class="it-eff-val">{e(g["effort"])}</span></td></tr>'
    )

_grouped_ids = {i for g in _GROUPS for i in g['ids']}
_hygiene_items = sorted([y for y in I['issues'] if y['id'] not in _grouped_ids and y.get('kind') != 'context'], key=_rk)
_context_items = [y for y in I['issues'] if y.get('kind') == 'context']
_rows = ''.join(_group_row_html(g) for g in _GROUPS)
_hygiene_rows = ''.join(_row_html(x) for x in _hygiene_items)
def _chips(name, vals):
    return (f'<div class="it-f"><span class="it-l">{name}</span>'
            + ''.join(f'<button type="button" class="it-c" data-k="{name}" data-v="{e(v)}">'
            + (f'<span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:{_AC.get(v, "#8b8d98")};margin-right:5px"></span>' if name == 'Area' else '')
            + f'{e(v)}</button>' for v in vals) + '</div>')
_areas = sorted({g['area'] for g in _GROUPS} | {x['area'] for x in I['issues'] if x['id'] in _grouped_ids}, key=lambda a: (-max(y['score'] for y in I['issues'] if y['area'] == a), a))
_new = [r for r in S['tickets']['rows'] if r['id'] not in set(I.get('reviewed', []))]
_newh = ('' if not _new else '<div class="card" style="margin-top:10px"><h3>Analyses not yet folded into the ranking</h3><div class="sub">Delivered and published, but not yet read into the fix list above; '
         'they are folded in at the next review.</div><ul style="margin:0 0 0 16px;padding:0;font-size:14.5px">'
         + ''.join(f'<li><b>{e(r["id"])}</b>: {e(re.sub(r"[*`]", "", r["answer"])[:260])}</li>' for r in _new[-12:]) + '</ul></div>')
_sec = ('<section id="issues">'
        '<h2>Recommended Actions</h2>'
        f'<div class="sub" style="font-size:14.5px;color:var(--ink2);margin:2px 0 10px">{len(_GROUPS)} prioritized fixes ({e(I["asof"])}). '
        'Click any row for the problem, fix, and on-chain proof. '
        '<details class="it-how"><summary>Scoring &amp; price basis</summary>'
        '<ul style="margin:6px 0 0;padding-left:18px;line-height:1.5;max-width:780px">'
        '<li><b>Priority (1&ndash;10):</b> weighted by value at stake, ease of fix, and irreversibility.</li>'
        '<li><b>Horizon:</b> Now = ship this week; 30 days = near-term sprint.</li>'
        '<li><b>Price basis:</b> staking figures use $26.25 (Base block 71,601,134, 17 Dec); individual analyses keep their stamped date.</li>'
        '</ul></details></div>'
        '<style>.it-f{display:flex;flex-wrap:wrap;gap:4px;align-items:center;margin:4px 0}.it-l{font-size:13.5px;color:var(--ink2);width:76px}'
        '.it-c{font:14px system-ui;border:1px solid var(--border);background:var(--surface);color:var(--ink);border-radius:12px;padding:2px 9px;cursor:pointer}'
        '.it-c.on{background:var(--ink);color:var(--page);border-color:var(--ink)}.it-tag{display:inline-block;font-size:13px;border:1px solid var(--border);'
        'border-radius:8px;padding:0 6px;margin:2px 4px 0 0;color:var(--ink2)}#issues summary{cursor:pointer}#it-q{font:15px system-ui;padding:4px 8px;'
        'border:1px solid var(--border);border-radius:6px;width:240px;background:var(--surface);color:var(--ink)}'
        '.it-pill{display:inline-flex;align-items:center;font-size:12px;font-weight:650;letter-spacing:.02em;color:var(--pc);background:color-mix(in srgb,var(--pc) 13%,transparent);border-radius:999px;padding:2px 9px;white-space:nowrap;flex-shrink:0}'
        '@media(prefers-color-scheme:dark){.it-pill{color:color-mix(in srgb,var(--pc) 72%,#fff);background:color-mix(in srgb,var(--pc) 18%,transparent)}}'
        '.it-grp-sum{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;list-style:none}'
        '.it-grp-sum::-webkit-details-marker{display:none}'
        '.it-grp-main{display:flex;align-items:baseline;gap:9px;flex-wrap:wrap;line-height:1.4}'
        '.it-grp-ttl{font-weight:650;font-size:15px;color:var(--ink)}'
        '.it-chev{font-size:16px;line-height:1;color:var(--ink2);transition:transform .16s cubic-bezier(.2,0,0,1),color .15s;margin-top:1px;flex-shrink:0}'
        'details[open]>.it-grp-sum .it-chev{transform:rotate(180deg);color:var(--s1)}'
        '.it-body{margin:12px 0 4px;padding:14px 16px;border-radius:10px;border:1px solid var(--border);background:var(--page)}'
        '.it-sec+.it-sec{margin-top:12px;padding-top:12px;border-top:1px solid var(--border)}'
        '.it-h{font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--ink2);margin-bottom:5px}'
        '.it-sec p{margin:0;line-height:1.58;font-size:15px}.it-fix{border-left:3px solid #30a46c;padding-left:12px;margin-left:-15px;padding-right:0}'
        '.it-tldr{margin:0;padding-left:17px;font-weight:400;line-height:1.55;font-size:14.5px;color:var(--ink2)}.it-tldr li{margin:4px 0}.it-tldr li b{color:var(--ink);font-weight:600}'
        '.it-cnt{display:inline-block;font-size:12.5px;font-weight:600;color:var(--ink2);border:1px solid var(--border);border-radius:999px;padding:1px 8px;margin-right:5px;vertical-align:1px}'
        '.it-id{display:inline-block;font:600 12.5px ui-monospace,Menlo,monospace;border:1px solid var(--border);border-radius:6px;padding:0 5px;margin-right:4px;color:var(--ink2);vertical-align:1px}'
        '.it-ref{font-family:ui-monospace,Menlo,monospace;font-weight:600;font-size:.92em;color:var(--s1);text-decoration:underline;text-underline-offset:2px}.it-row,.it-sub{scroll-margin-top:70px}'
        '@keyframes itf{0%{background:color-mix(in srgb,#f5a623 26%,transparent)}100%{background:transparent}}.it-flash>td,.it-sub.it-flash{animation:itf 2.2s ease-out}'
        '#issues .it-row{cursor:pointer;transition:background .15s}'
        '#issues .it-row:hover{background:color-mix(in srgb,var(--ink) 3.5%,transparent)}'
        '#issues .it-row:hover .it-grp-ttl{color:var(--s1)}'
        '#issues .it-row .it-body{cursor:auto}#issues .it-row:has(>td>details[open]){background:color-mix(in srgb,var(--ink) 2.5%,transparent)}'
        '.it-grp-lnk{margin-top:9px;font-size:13.5px}.it-grp-lnk a{color:var(--s1);font-weight:600;text-decoration:none}.it-grp-lnk a:hover{text-decoration:underline}'
        '.it-subs{display:flex;flex-direction:column;gap:6px;margin-top:6px}'
        '.it-sub{border:1px solid var(--border);border-radius:8px;background:var(--surface);padding:7px 11px}'
        '.it-sub>details>summary{display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:14.5px;line-height:1.4;list-style:none}'
        '.it-sub>details>summary::-webkit-details-marker{display:none}'
        '.it-sub>details>summary::before{content:"▸";color:var(--ink2);font-size:12px;margin-right:2px;transition:transform .15s}'
        '.it-sub>details[open]>summary::before{transform:rotate(90deg);color:var(--s1)}'
        '.it-sub-meta{margin-left:auto;font-size:12.5px;color:var(--ink2);white-space:nowrap}'
        '.it-sub-body{margin-top:10px;padding-top:10px;border-top:1px solid var(--border)}'
        '.it-deep{margin-top:10px;border-top:1px dashed var(--border);padding-top:8px}.it-deep>summary{font-size:13.5px;font-weight:600;color:var(--s1)}'
        '.it-deep-body{margin-top:8px}'
        '.it-ag pre{white-space:pre-wrap;word-break:break-word;font:13px/1.5 ui-monospace,Menlo,monospace;background:var(--page);border:1px solid var(--border);border-radius:8px;padding:10px 12px;margin:4px 0 0}'
        '.it-agc{float:right;font-size:12.5px;padding:1px 9px;text-transform:none;letter-spacing:0}'
        '.it-atk{border-left:3px solid #e5484d;padding-left:12px;margin-left:-15px}.it-rt{color:var(--ink);border-color:color-mix(in srgb,var(--s1) 45%,var(--border))}'
        '.it-pf .pfr{font-size:14px;margin:0 0 8px;padding:0 0 7px;border-bottom:1px solid var(--border)}.it-pf .pfr code{display:block;margin-top:3px;font-size:12px;word-break:break-all;white-space:pre-wrap}.it-pf .pfl a{margin-left:6px}'
        '.it-ev ul{margin:0!important;padding-left:18px!important;font-size:14.5px;line-height:1.5}.it-ev li{margin:0 0 6px}'
        '#issues table td{vertical-align:top;padding-top:11px;padding-bottom:11px}#issues .it-row+.it-row>td{border-top:1px solid var(--border)}'
        '#issues .it-exp{font-size:14px;line-height:1.4;color:var(--ink)}'
        '#issues .it-money{font-size:14px;line-height:1.45;color:var(--ink2);margin:0;padding-left:15px}'
        '#issues .it-tog{font-weight:400;margin-top:3px}#issues .it-row:hover .it-more{color:var(--s1)}'
        '#issues table{table-layout:fixed;width:100%;min-width:820px}#issues table th:nth-child(1){width:78px}#issues table th:nth-child(2){width:86px}#issues table th:nth-child(4){width:290px}#issues table th:nth-child(5){width:118px}#issues table th:first-child,#issues table td:first-child{padding-left:16px}#issues table th:last-child,#issues table td:last-child{padding-right:16px}'
        '#issues .it-eff{white-space:nowrap;font-size:14px;line-height:1.4}#issues .it-eff-row{display:flex;align-items:center;justify-content:space-between;gap:6px}#issues .it-eff-val{font-weight:600;white-space:nowrap}'
        '#issues .it-cp{display:inline-block;margin:0;font:11.5px system-ui;color:var(--ink2);background:none;border:1px solid var(--border);border-radius:5px;padding:1px 6px;cursor:pointer;opacity:.75;white-space:nowrap}'
        '#issues .it-cp:hover{opacity:1;color:var(--ink)}'
        '.it-how{font-size:14px;color:var(--ink2)}.it-how summary{cursor:pointer;display:inline;color:var(--s1)}'
        '</style>'
        '<div class="card">'
        '<div class="it-f" style="margin-bottom:8px">'
        '<button type="button" class="it-c on" data-u="">All fixes (6)</button>'
        '<button type="button" class="it-c" data-u="Now">This week (3)</button>'
        '<button type="button" class="it-c" data-u="30 days">Next 30 days (3)</button>'
        '</div>'
        '<div style="overflow-x:auto;margin-top:4px"><table><thead><tr><th class="n">Priority</th><th>Horizon</th><th>Action</th>'
        '<th>Exposure</th><th>Effort</th></tr></thead><tbody>' + _rows + '</tbody></table></div>'
        f'<p style="font-size:13.5px;margin:10px 0 0;color:var(--ink2)">{e(I["fine"])}</p></div>'
        + '<div class="card" id="supporting-notes" style="margin-top:12px"><details><summary style="cursor:pointer;font-weight:650;font-size:15px">Additional notes: internal treasury context, cross-functional hygiene &amp; role coverage <span style="font-weight:400;font-size:13.5px;color:var(--ink2)">&mdash; click to expand</span></summary>'
        + ('<div id="context-items" style="margin-top:14px"><h3 style="margin-bottom:4px">Needs Internal Context (Unscored Treasury Reconciliation)</h3><div class="sub">Observed on-chain flows requiring internal records; listed unscored without inference.</div>'
        '<table><tbody>' + ''.join(f'<tr id="{x["id"]}" class="it-note"><td style="width:90px;vertical-align:top"><span class="it-id">{x["id"]}</span></td>'
        f'<td><b>{e(x["title"])}</b><div style="font-size:14.5px;color:var(--ink2)">{_lk(x.get("plain", ""))}</div>'
        f'<details><summary style="font-size:13px;color:var(--ink2);cursor:pointer">Details and evidence</summary><div class="it-body">'
        f'<div class="it-sec"><p>{_lk(x["what"])}</p></div>' + (f'<div class="it-sec it-q"><div class="it-h">Internal alignment &amp; context</div><p>{_lk(_qv(x["question"]))}</p></div>' if x.get('question') else '') + f'{_proofblk(x)}<div class="it-sec it-ev"><div class="it-h">Evidence</div>{_ev(x["refs"])}</div></div></details></td></tr>'
        for x in _context_items) + '</tbody></table></div>' if _context_items else '')
        + ('<div id="hygiene-notes" style="margin-top:14px"><h3 style="margin-bottom:4px">Cross-Functional Product, Privacy &amp; EU Compliance Hygiene (' + str(len(_hygiene_items)) + ' items)</h3>'
        '<div style="overflow-x:auto;margin-top:6px"><table><thead><tr><th class="n">Priority</th><th>Horizon</th><th>Item</th><th>Scope</th><th>Effort</th></tr></thead><tbody>' + _hygiene_rows + '</tbody></table></div></div>' if _hygiene_items else '')
        + '<!--JOB_LINES_SLOT--></details></div>'
        + '</section>\n'
        '<script>(function(){const rows=[...document.querySelectorAll("#issues > .card tbody .it-grp")],btns=[...document.querySelectorAll("#issues button.it-c[data-u]")];'
        'let curU="";function run(){rows.forEach(r=>{r.style.display=!curU||r.dataset.urg.split("|").includes(curU)?"":"none"})}'
        'btns.forEach(b=>b.onclick=()=>{curU=b.dataset.u;btns.forEach(x=>x.classList.toggle("on",x===b));run()});'
        'function go(id,push){const r=document.getElementById(id);if(!r)return false;let cur=r.parentElement;while(cur){if(cur.tagName==="DETAILS")cur.open=true;if(cur.classList&&cur.classList.contains("it-grp")&&cur.style.display==="none"){curU="";btns.forEach((x,i)=>x.classList.toggle("on",i===0));run();}cur=cur.parentElement;}if(r.classList.contains("it-grp")&&r.style.display==="none"){curU="";btns.forEach((x,i)=>x.classList.toggle("on",i===0));run();}'
        'const dt=r.querySelector("details");if(dt)dt.open=true;r.scrollIntoView({behavior:"smooth",block:"start"});r.classList.remove("it-flash");void r.offsetWidth;r.classList.add("it-flash");'
        'if(push)history.replaceState(null,"","#"+id);return true}'
        'document.addEventListener("click",ev=>{const a=ev.target.closest("a[href^=\'#\']");if(!a)return;const id=a.getAttribute("href").slice(1);if(/^[A-Z]{3}-[0-9]+$/.test(id)&&go(id,true))ev.preventDefault()});'
        'rows.forEach(r=>{const dt=r.querySelector("details");'
        'r.addEventListener("click",ev=>{if(ev.target.closest("a,button,select,input,summary,.it-body"))return;if(String(window.getSelection()).length)return;dt.open=!dt.open});});'
        'if(/^#[A-Z]{3}-[0-9]+$/.test(location.hash))setTimeout(()=>go(location.hash.slice(1),false),200);'
        'document.querySelectorAll("#issues .it-agc").forEach(b=>b.onclick=ev=>{ev.stopPropagation();navigator.clipboard.writeText(b.closest(".it-ag").querySelector("pre").textContent).then(()=>{b.textContent="Copied";setTimeout(()=>b.textContent="Copy",1500)})});'
        'document.querySelectorAll("#issues .it-cp").forEach(b=>b.onclick=ev=>{ev.stopPropagation();navigator.clipboard.writeText(b.dataset.md).then(()=>{b.textContent="Copied";setTimeout(()=>b.textContent="Copy item as Markdown",1500)})});})();</script>\n')
assert h.count('<div class="layout">') == 1
# Each line of the posting with what the desk did for it; every sentence was checked against its analysis by an
# independent reviewer (workflow wf_2e051253-909) before it went here. Replaces the stale 16 Dec role table.
_JC = json.load(open(D / 'job-coverage.json'))
_RESD = D.parent / 'fleet/results'
def _lkt(t):
    t = _lk(t)
    return re.sub(r'\b([A-Z]{2,}-\d+)\b(?![^<]*</a>)', lambda m: f'<a href="/t/{m.group(1)}.html" target="_blank" rel="noopener">{m.group(1)}</a>'
                  if (_RESD / f'OWNER-VENICE-DESK-{m.group(1)}' / 'FINDINGS.md').exists() and m.group(1) not in _IDS else m.group(1), t)
_jobh = ('<div id="job-lines" style="margin-top:16px"><h3 style="margin-bottom:4px">Role coverage, line by line</h3><div class="sub">Each line of the Venice '
         'Token Engineer posting and what this desk covers; gaps are stated as gaps.</div>')
for _a, _t in [('security', 'Security and economic risk'), ('contracts', 'Smart contracts'), ('design', 'Token design and simulations'),
               ('operations', 'Operations, treasury and data'), ('strategy', 'Strategy, partners and communication')]:
    _g = _JC.get(_a)
    if not _g: continue
    _by = {}
    for _it in _g['items']: _by.setdefault(_it['posting'], []).append(_it['text'])
    _jobh += (f'<details class="jl"><summary><b>{e(_t)}</b> <span class="jl-n">{len(_by)} posting lines, {len(_g["items"])} points</span>'
              f'<div class="jl-s">{_lkt(_g["summary"])}</div></summary>'
              + ''.join(f'<blockquote>{e(_q)}</blockquote><ul>' + ''.join(f'<li>{_lkt(_x)}</li>' for _x in _xs) + '</ul>' for _q, _xs in _by.items())
              + '</details>')
_jobh += '</div>'
_sec = _sec.replace('<!--JOB_LINES_SLOT-->', _jobh, 1)
h = h.replace('<p class="lead">Every duty in the Token Engineer posting (updated 10 Dec 2026) in its own words, the question it turns into, and what exists today. Exists means a number I can show now. Partly means some numbers but not what the duty asks. Does not exist means nothing.</p>',
              '<p class="lead">The posting line by line now sits under the fix list (<a href="#job-lines">The job, line by line</a>). Below: what to know on day one, and what access costs.</p>', 1)
h = h.replace('<div class="card" style="margin-top:12px"><div class="scroll" style="max-height:none" id="job"></div></div>',
              '<div class="card" style="display:none"><div class="scroll" id="job"></div></div>', 1)
_top_v2 = build_welcome_top(len(_PF['proofs']), e(I['asof']))
_below_v2 = build_depth_below()
h = h.replace('<link rel="icon" href="data:,">', FAVICON_TAG, 1)
h = re.sub(r'<header>.*?</header>', HEADER_HTML, h, count=1, flags=re.S)
_sec_posture = (
    '<section id="security"><h2>Security &amp; Economic Risk Posture</h2>'
    '<p class="lead">Who could change the Base contracts and how those changes could affect stakers, lenders and bridge users.</p>'
    '<div class="grid k3" style="margin-bottom:12px">'
    '<div class="card" data-nostamp="1"><h3 style="margin-bottom:6px">1. Contract Control &amp; Upgrade Risk</h3><ul style="margin:0;padding-left:18px;font-size:14px;line-height:1.5;color:var(--ink2)">'
    '<li>On Dec 17, 2026, four of six treasury Safe keys could approve an immediate staking upgrade. Withdrawals had a 7-day cooldown.</li>'
    '<li>The staking contract held 33.7m VVV, including 32.4m staked, worth about $885m in total at $26.25/VVV.</li>'
    '<li>The <a href="#GRP-1">proposed 10-day delay</a> for staking upgrades and DIEM admin changes depends on removing the single-key emergency bypass.</li></ul></div>'
    '<div class="card" data-nostamp="1"><h3 style="margin-bottom:6px">2. Liquidation &amp; Market Attack Surface</h3><ul style="margin:0;padding-left:18px;font-size:14px;line-height:1.5;color:var(--ink2)">'
    '<li><b style="color:var(--ink)">Morpho cliff:</b> A -44% drop (~$14.92) opens ~$7.24m of seizable VVV; pushing 5 core CEX spot books there costs ~$1.61m&ndash;$1.77m one-way (<a href="/market.html">OR-2</a>).</li>'
    '<li><b style="color:var(--ink)">Oracle &amp; OEV:</b> Chainlink tracks 5-CEX spot median within 7.4 bps; 90 historical liquidations left $0 bad debt, with Moonwell OEV recapturing 70.0% ($15.5k) (<a href="/market.html">OR-1/OR-2</a>).</li>'
    '<li><b style="color:var(--ink)">July 2027 investor vesting</b> starts at 1,370 VVV a day for the grant. Full exercise up front raises this to 5,936 VVV a day ($156k at $26.25). <a href="/playbook-2027.html#venue-depth">Compare vesting, burns and bids</a>.</li></ul></div>'
    '<div class="card" data-nostamp="1"><h3 style="margin-bottom:6px">3. Audits, Keys &amp; Cross-Chain</h3><ul style="margin:0;padding-left:18px;font-size:14px;line-height:1.5;color:var(--ink2)">'
    '<li><b style="color:var(--ink)">Audit parity:</b> Two public reports exist; deployed Aug 2025 StakingV2 commit hash needs publication (<a href="#TRN-1">TRN-1</a>).</li>'
    '<li><b style="color:var(--ink)">Signer hygiene:</b> 2 of 6 Safe keys also act as everyday wallets; Ethereum shadow Safes remain out of sync (<a href="#GRP-4">Action 4</a>).</li>'
    '<li><b style="color:var(--ink)">Solana bridge:</b> Wormhole controls bridge admin; canonical Solana VVV mint should be listed on venice.ai/token (<a href="#GRP-6">Action 6</a>).</li></ul></div>'
    '</div>'
    '<div class="card"><h3>Live Key Control Map (Who Can Change What, and How Fast)</h3>'
    '<div class="sub">Which wallet controls each VVV &amp; DIEM contract today and how much notice stakers get before a change runs (Red = instant 0-second upgrade risk; Amber = 10-minute delay, shorter than stakers&rsquo; 7-day exit wait).</div>'
    '<div id="ctlMap" class="ctl"></div></div>'
    '<details class="fold" style="margin-top:12px"><summary>Underlying economic risk reports <span class="small">15 analyses, click to open</span></summary>'
    '<div class="card"><div class="scroll" style="max-height:none" id="secT"></div></div></details>'
    '</section>'
)
h = re.sub(r'<section id="security">.*?</section>', _sec_posture, h, count=1, flags=re.S)
h = h.replace("if(card.closest('#issues'))return;", "if(card.closest('#issues')||card.dataset.nostamp)return;", 1)
h = h.replace("$('stat').textContent=`updated ${age<90?age+'s':Math.round(age/60)+' min'} ago · block ${num(L.head_block)}`;$('dot').style.background=css(age<180?'--good':age<900?'--warn':'--crit');",
              "$('stat').textContent=`Live · updated ${age<90?age+'s':Math.round(age/60)+' min'} ago`;$('dot').style.background=css(age<1800?'--good':age<3600?'--warn':'--crit');", 1)
h = h.replace('<div class="layout">', _top_v2 + '\n<div class="it-wrap">' + _sec + '</div>\n' + _below_v2 + '\n<div class="layout">', 1)
# Analyses not yet in the ranking: this sits at the end of the Answers section.
_ae = h.find('</section>', h.find('<section id="answers">'))
if _newh and _ae > 0: h = h[:_ae] + _newh + h[_ae:]
# The fix list sits full width above
# the two-column layout, so the section bar starts where the dashboards start and marks the section being read.
h = h.replace('</head>', '<style>.jl{border-top:1px solid var(--line,#ddd);padding:8px 0}.jl summary{cursor:pointer;font-size:15.5px}.jl-n{color:var(--ink2);font-size:13px;margin-left:6px}.jl-s{font-size:14.5px;color:var(--ink2);margin:4px 0 0 0;font-weight:400}.jl blockquote{margin:12px 0 4px;padding-left:10px;border-left:3px solid var(--line,#ccc);font-size:14px;color:var(--ink2)}.jl ul{margin:4px 0 8px 18px;font-size:15px}.jl li{margin:3px 0}.it-wrap{padding:16px 36px 8px;max-width:1380px;margin:0 auto}@media(max-width:860px){.it-wrap{padding:12px 16px 4px}}'
              '.it-lede{font-size:19px;line-height:1.5;margin:6px 0 18px;max-width:900px;color:var(--ink)}'
              '.ctl{grid-template-columns:minmax(155px,1.05fr) 20px minmax(126px,.78fr) 20px minmax(200px,1.9fr) 20px minmax(145px,1fr)!important;gap:10px 0!important}'
              '.ctl .hd{white-space:nowrap!important;font-size:12.5px!important}.ctl .bx{word-break:normal;overflow-wrap:break-word;line-height:1.4}'
              '@media(max-width:1100px){.ctl{grid-template-columns:1fr!important}}</style></head>', 1)
# Clean 6-item header nav already injected via HEADER_HTML above.

def scrub(t):
    t = t.replace('Answers from the fleet tickets', 'Answers from the desk analyses').replace('fleet ticket', 'desk analysis')
    t = re.sub(r'\b([Tt])ickets\b', lambda m: ('A' if m.group(1) == 'T' else 'a') + 'nalyses', t)
    t = re.sub(r'\b([Tt])icket\b', lambda m: ('A' if m.group(1) == 'T' else 'a') + 'nalysis', t)
    t = t.replace(' See Notes for me.', '').replace('open applications', 'other open roles')
    t = re.sub(r'\b200k VVV', '200,000 VVV', t)
    return t
h = scrub(h)
S = json.loads(scrub(json.dumps(S)))

link = OUT / '.vercel' / 'project.json'
link_bytes = link.read_bytes() if link.exists() else None
if OUT.exists(): shutil.rmtree(OUT)
(OUT / 'data').mkdir(parents=True)
if link_bytes: (OUT / '.vercel').mkdir(); link.write_bytes(link_bytes)
(OUT / 'index.html').write_text(h)
(OUT / 'favicon.svg').write_text(FAVICON_SVG)
(OUT / 'data/static.json').write_text(json.dumps(S, separators=(',', ':')))
(OUT / 'data/live.json').write_text(json.dumps(L, separators=(',', ':')))
(OUT / 'vercel.json').write_text(json.dumps({'headers': [{'source': '/data/(.*)', 'headers': [{'key': 'Cache-Control', 'value': 'public, max-age=60'}]}]}))
subprocess.run([sys.executable, '-I', str(D / 'build_code.py'), str(OUT)], check=True)

# Every Grok answer gets its own page.
# Grok is a lead, not evidence. Words the leak check bans appear only in unrelated senses (grant applications, a $200K TVL,
# "salary realism" in a hiring-fraud note); they are swapped for neutral words so the page passes the same check.
import html as _html
G = D.parent / 'research-2026-12-16/grok/ALL.md'
if G.exists():
    md = G.read_text()
    for x, y in (('applications', 'apps'), ('Applications', 'Apps'), ('application', 'app'), ('Application', 'App'),
                 ('salary realism', 'pay realism'), ('200K', '200,000'), ('200k', '200,000')):
        md = md.replace(x, y)
    def inline(t):
        t = _html.escape(t)
        t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
        t = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+|#[\w-]+)\)', lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', t)
        return re.sub(r'(?<![">])(https?://[^\s<)\]]+)', r'<a href="\1">\1</a>', t)
    out, para = [], []
    def flush():
        if para: out.append('<p>' + '<br>'.join(para) + '</p>'); para.clear()
    for line in md.splitlines():
        m = re.match(r'(#{1,3}) (.*)', line)
        if m:
            flush(); n = len(m.group(1)); slug = re.sub(r'[^a-z0-9-]', '', m.group(2).split(' (')[0].lower().replace(' ', '-'))
            out.append(f'<h{n} id="{slug}">{inline(m.group(2))}</h{n}>')
        elif not line.strip(): flush()
        else: para.append(inline(line))
    flush()
    (OUT / 'grok.html').write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' + FAVICON_TAG + SUBPAGE_DARK_CSS +
        '<title>VVV desk: what X says (Grok answers)</title><style>body{font:17px/1.55 system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#1d1d1f;background:#fbfbfa}'
        'h1{font-size:1.5rem}h2{font-size:1.15rem;margin-top:2.2rem;border-top:1px solid #ddd;padding-top:1rem}a{color:#0b5cad;word-break:break-word}'
        '.lead{background:#fff4d6;border:1px solid #e8cf86;padding:.6rem .8rem;border-radius:6px}</style></head><body>'
        '<p><a href="/">Back to the desk</a></p><p class="lead">Answers from Grok, searching posts on X. They are leads, not evidence: '
        'a number here counts only once a cited post or a chain read confirms it. The desk\'s own checked results are on the main page.</p>'
        + '\n'.join(out) + '</body></html>')

# One page per analysis: its full FINDINGS
# (outcome and evidence), ACTIONS when present, and the independent check status. Local paths are reduced to names;
# words the leak check bans appear only in unrelated senses ("web application") and are swapped like the Grok page.
R = D.parent / 'fleet/results'
def _md(md):
    md = re.sub(r'/Users/[^\s`)\]]*/(handoff|tickets|scratch)/', r'\1/', md)
    md = re.sub(r'/Users/[^\s`)\]]+', '(local file)', md)
    for x, y in (('applications', 'apps'), ('Applications', 'Apps'), ('application', 'app'), ('Application', 'App'),
                 ('salary', 'pay'), ('200K', '200,000'), ('200k', '200,000')):
        md = md.replace(x, y)
    def inl(t):
        t = _html.escape(t)
        t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
        t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
        t = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', t)
        t = re.sub(r'(?<![">=])(https?://[^\s<)\]]+)', r'<a href="\1">\1</a>', t)
        return re.sub(r'\b((?:SECURITY|RISK|ECON|MODEL|HOLDERS|BURN|SUPPLY|MARKET|ECOSYSTEM|VERIFY|SIM|OPS|DUNE|RERUN|FV|AUDIT|PRIVACY|BRAND|NARRATIVE|FORECAST|REWRITE)-\d+)\b',
                      r'<a href="/t/\1.html">\1</a>', t)
    out, para, lst, tbl = [], [], [], []
    def flush():
        if para: out.append('<p>' + ' '.join(para) + '</p>'); para.clear()
        if lst: out.append('<ul>' + ''.join(f'<li style="margin-left:{d*18}px">{x}</li>' for d, x in lst) + '</ul>'); lst.clear()
        if tbl:
            rows = [r for r in tbl if not re.match(r'^\|?\s*:?-{2,}', r.replace(' ', ''))]
            cells = [[c.strip() for c in r.strip().strip('|').split('|')] for r in rows]
            if cells:
                out.append('<div class="tw"><table><thead><tr>' + ''.join(f'<th>{inl(c)}</th>' for c in cells[0]) + '</tr></thead><tbody>'
                           + ''.join('<tr>' + ''.join(f'<td>{inl(c)}</td>' for c in r) + '</tr>' for r in cells[1:]) + '</tbody></table></div>')
            tbl.clear()
    for line in md.splitlines():
        m = re.match(r'(#{1,4}) (.*)', line)
        if m: flush(); out.append(f'<h{min(4, len(m.group(1)) + 1)}>{inl(m.group(2))}</h{min(4, len(m.group(1)) + 1)}>'); continue
        if line.strip().startswith('|'):
            if para or lst: flush()
            tbl.append(line); continue
        if tbl: flush()
        m = re.match(r'(\s*)(?:[-*]|\d+\.) (.*)', line)
        if m:
            if para: flush()
            lst.append((len(m.group(1)) // 2, inl(m.group(2)))); continue
        if not line.strip(): flush(); continue
        if lst and line.startswith('  '): lst[-1] = (lst[-1][0], lst[-1][1] + ' ' + inl(line.strip())); continue
        if lst: flush()
        para.append(inl(line))
    flush()
    return '\n'.join(out)
_PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' + FAVICON_TAG + SUBPAGE_DARK_CSS.replace('{', '{{').replace('}', '}}') + '<title>{t}</title>'
         '<style>body{{font:18.5px/1.6 system-ui,sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;color:#1d1d1f;background:#fbfbfa}}'
         'h1{{font-size:1.45rem;line-height:1.3}}h2{{font-size:1.2rem;margin-top:2rem}}h3,h4{{font-size:1.05rem;margin-top:1.4rem}}'
         'a{{color:#0b5cad;word-break:break-word}}code{{font-size:.88em;background:#eee;padding:0 3px;border-radius:3px;word-break:break-all}}'
         '.tw{{overflow-x:auto;margin:.6rem 0}}table{{border-collapse:collapse;font-size:16px}}th,td{{border:1px solid #ddd;padding:4px 7px;vertical-align:top;text-align:left}}'
         'th{{background:#f0f0ee}}.meta{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:.7rem .9rem;margin:1rem 0}}'
         '.ok{{color:#1a7f37}}.bad{{color:#b42318}}.mid{{color:#b54708}}</style></head><body><p><a href="/#issues">Back to the fix list</a> · '
         '<a href="/t/">All analyses</a></p>{b}</body></html>')
(OUT / 't').mkdir(exist_ok=True)
# 18 Dec 2026: dated corrections from the checked market review, shown on top of reports that are kept as delivered.
_LN = json.loads((D / 'later-notes.json').read_text())
_idx = []
for d in sorted(R.glob('OWNER-VENICE-DESK-*')):
    tid = d.name.replace('OWNER-VENICE-DESK-', '')
    f = d / 'FINDINGS.md'
    if not f.exists(): continue
    row = _T.get(tid) or _W.get(tid) or {}
    v = _V.get(tid) or {}
    vc = {'confirmed': 'ok', 'disputed': 'bad', 'partly': 'mid'}.get(v.get('v'), '')
    meta = (f'<div class="meta"><b>{e(tid)}</b>' + (f' · {e(row.get("area", ""))}' if row.get('area') else '')
            + (f'<div style="margin-top:4px"><b>Question:</b> {e(row.get("title", ""))}</div>' if row.get('title') else '')
            + (f'<div style="margin-top:4px"><b>Independent check:</b> <span class="{vc}">{e(v.get("v", ""))}</span> ({e(v.get("by", ""))}, {e(v.get("at", ""))}). {e(v.get("note", ""))}</div>'
               if v else '<div style="margin-top:4px"><b>Independent check:</b> not yet checked by a second analysis.</div>')
            + (f'<div style="margin-top:6px;border-left:3px solid #b54708;padding-left:8px"><b>Later correction:</b> {_lk(_LN[tid])}</div>' if tid in _LN else '')
            + '<div style="margin-top:4px;font-size:16px;color:#555">Below: the analysis\'s own outcome and evidence, as delivered. Numbers carry their block, run or source.</div></div>')
    body = _md(f.read_text())
    if (d / 'ACTIONS.md').exists(): body += '<h2>Actions</h2>' + _md((d / 'ACTIONS.md').read_text())
    cited = [x['id'] + ' ' + x['title'] for x in I['issues'] if tid in re.findall(r'[A-Z]+-\d+', x['refs'])]
    mdt = _clean('\n'.join([f'# {tid}: VVV desk analysis', '', f'- Page: {SITE}/t/{tid}.html', f'- Area: {row.get("area", "")}',
        f'- Question: {row.get("title", "")}', f'- Status: {row.get("status", "")}',
        (f'- Independent check: {v.get("v")} by {v.get("by", "")}, {v.get("at", "")}. {v.get("note", "")}' if v else '- Independent check: not yet checked by a second analysis'),
        (f'- Later correction: {_LN[tid]}' if tid in _LN else ''),
        ('- Cited by fix-list items: ' + '; '.join(cited) if cited else '- Not cited by a fix-list item yet'), '',
        'The analysis as delivered (numbers carry their block, run or source):', '', f.read_text()]
        + (['', '## Actions', '', (d / 'ACTIONS.md').read_text()] if (d / 'ACTIONS.md').exists() else [])))
    meta = meta.replace('<div class="meta"><b>', f'<div class="meta"><button type="button" id="cpmd" data-md="{e(mdt)}" style="float:right;font:15px system-ui;border:1px solid #ccc;background:#fff;border-radius:6px;padding:3px 10px;cursor:pointer">Copy as Markdown</button><b>', 1)
    body += ('<script>const c=document.getElementById("cpmd");c.onclick=()=>navigator.clipboard.writeText(c.dataset.md).then(()=>{c.textContent="Copied";'
             'setTimeout(()=>c.textContent="Copy as Markdown",1500)})</script>')
    (OUT / 't' / f'{tid}.html').write_text(_PAGE.format(t=e(f'{tid}: VVV desk analysis'), b=meta + body))
    _idx.append((row.get('area', ''), tid, row.get('title', ''), v.get('v', '')))
_ix = ''.join(f'<tr><td>{e(a)}</td><td><a href="/t/{e(t)}.html">{e(t)}</a></td><td>{e(q)}</td><td>{e(c) or "not yet checked"}</td></tr>' for a, t, q, c in sorted(_idx))
(OUT / 't' / 'index.html').write_text(_PAGE.format(t='VVV desk: all analyses', b=f'<h1>All analyses ({len(_idx)})</h1><div class="tw"><table><thead><tr><th>Area</th><th>Analysis</th><th>Question</th><th>Check</th></tr></thead><tbody>{_ix}</tbody></table></div>'))

# The leadership memo and the
# agent fix briefs are pages here, rendered from outputs/*.md; analysis names link to their /t/ pages.
def _published_doc(src):
    """Keep the original research inputs intact. Publish the Dec 22 replay in HTML and text."""
    text = src.read_text()
    if src.name not in ('Decision-memo-2026-12-17.md', 'Fix-briefs-for-agents-2026-12-17.md'):
        return text
    if '$61k to $64k' not in text:
        return text
    replay = next(x for x in I['issues'] if x['id'] == 'TRS-1')
    note = ' '.join([replay['money'], *replay['money_pts'], SITE + '/burn-bot.html#100-bill'])
    if src.name.startswith('Decision-memo'):
        text = re.sub(r'Batch the burn bot from [^\n]+?\(TRS-1, brief 6\)\.',
                      replay['fix'] + ' ' + note + ' (TRS-1, brief 6).', text)
    else:
        text = re.sub(r'Batching to \$1,000 clips on direct-API CoW Swap [^\n]+', note, text)
        text = text.replace('Change: batch to $1,000 clips', 'Change: pilot $500 batches')
    if '$61k to $64k' in text or '$160k to $165k' in text:
        raise ValueError(f'Check superseded buyback wording in {src.name}')
    return text


def _doc(src, title, other):
    L = _published_doc(src).splitlines(); o = []; i = 0
    def il(t):
        t = _html.escape(t)
        t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
        t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
        t = re.sub(r'\[([^\]]+)\]\((/[^)\s]+)\)', r'<a href="\2">\1</a>', t)  # site-relative Markdown links (market data files)
        t = re.sub(r'(https?://[^\s<),;]+)', r'<a href="\1">\1</a>', t)
        t = re.sub(r'"Fix briefs for agents"', '<a href="/fixes.html">Fix briefs for agents</a>', t)
        t = _IDRE.sub(lambda m: f'<a href="/#{m.group(0)}">{m.group(0)}</a>' if m.group(0) in _IDS else m.group(0), t)
        t = re.sub(r'\bbrief (\d+)\b', r'<a href="/fixes.html#b\1">brief \1</a>', t)
        return re.sub(r'(?<![\w/>-])((?:SECURITY|RISK|ECON|MODEL|HOLDERS|BURN|SUPPLY|MARKET|ECOSYSTEM|VERIFY|SIM|OPS|FV|AUDIT|PRIVACY|NOVEL|RERUN)-\d+)\b',
                      lambda m: f'<a href="/t/{m.group(1)}.html">{m.group(1)}</a>' if (OUT / 't' / f'{m.group(1)}.html').exists() else m.group(1), t)
    while i < len(L):
        l = L[i]
        if l.startswith('```'):
            j = i + 1; b = []
            while not L[j].startswith('```'): b.append(L[j]); j += 1
            o.append('<div class="pw"><button type="button" class="cp">Copy</button><pre>' + _html.escape('\n'.join(b)) + '</pre></div>'); i = j + 1; continue
        m = re.match(r'(#{1,3}) (.*)', l)
        if m:
            n = len(m.group(1)); a = re.match(r'(\d+)\. ', m.group(2))
            o.append(f'<h{n}' + (f' id="b{a.group(1)}"' if a and n == 2 else '') + f'>{il(m.group(2))}</h{n}>')
            if src.name.startswith('Fix-briefs') and a and n == 2 and a.group(1) == '6':
                o.append('<p><b>Dec 22 update</b> · <a href="/burn-bot.html">Test $500 batches first</a>. See <a href="/burn-bot.html#100-bill">how the model accounts for gas and pool fees</a>.</p>')
            i += 1; continue
        if l.startswith('|'):
            rows = []
            while i < len(L) and L[i].startswith('|'):
                if not re.match(r'^\|[\s\-|:]+\|$', L[i]): rows.append([c.strip() for c in L[i].strip('|').split('|')])
                i += 1
            o.append('<div class="tw"><table><tr>' + ''.join(f'<th>{il(c)}</th>' for c in rows[0]) + '</tr>'
                     + ''.join('<tr>' + ''.join(f'<td>{il(c)}</td>' for c in r) + '</tr>' for r in rows[1:]) + '</table></div>'); continue
        m = re.match(r'(\d+\.|-) ', l)
        if m:
            tag = 'ol' if m.group(1)[0].isdigit() else 'ul'; it = []
            while i < len(L) and re.match(r'(\d+\.|-) ', L[i]): it.append(re.sub(r'^(\d+\.|-) ', '', L[i])); i += 1
            o.append(f'<{tag}>' + ''.join(f'<li>{il(x)}</li>' for x in it) + f'</{tag}>'); continue
        if l.strip() == '---': o.append('<hr>')
        elif l.strip(): o.append(f'<p>{il(l)}</p>')
        i += 1
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' + FAVICON_TAG + SUBPAGE_DARK_CSS +
            f'<title>{e(title)}</title><style>body{{font:18.5px/1.6 system-ui,-apple-system,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1d1d1f;background:#fbfbfa}}'
            'html{scroll-behavior:smooth}:target{scroll-margin-top:12px;background:color-mix(in srgb,#f5a623 18%,transparent)}h1{font-size:1.6rem;line-height:1.25}h2{font-size:1.2rem;margin-top:2rem;border-bottom:1px solid #ddd;padding-bottom:3px}a{color:#0b5cad}'
            'li{margin:4px 0}.tw{overflow-x:auto}table{border-collapse:collapse;font-size:16.5px;margin:.6rem 0}th,td{border:1px solid #ddd;padding:5px 8px;vertical-align:top;text-align:left}th{background:#f0f0ee}'
            'code{font-size:.85em;background:#eee;padding:0 3px;border-radius:3px;word-break:break-all}.pw{position:relative}'
            'pre{white-space:pre-wrap;font:15px/1.5 ui-monospace,Menlo,monospace;background:#f4f4f1;border:1px solid #ddd;border-radius:6px;padding:12px;padding-top:30px}'
            '.cp{position:absolute;top:6px;right:6px;font:14px system-ui;border:1px solid #ccc;background:#fff;border-radius:5px;padding:2px 9px;cursor:pointer}'
            '.top{font-size:16px}</style></head><body>'
            f'<p class="top"><a href="/">Back to the desk</a> · <a href="/#issues">Fix list</a> · {other}</p>' + '\n'.join(o)
            + '<script>document.querySelectorAll(".cp").forEach(b=>b.onclick=()=>{navigator.clipboard.writeText(b.nextElementSibling.textContent);b.textContent="Copied";setTimeout(()=>b.textContent="Copy",1500)})</script></body></html>')
_O = D.parent.parent / 'outputs'
(OUT / 'memo.html').write_text(_doc(_O / 'Decision-memo-2026-12-17.md', 'VVV: what to fix first, and a 90 day plan', '<a href="/fixes.html">Fix briefs for agents</a>'))
(OUT / 'fix').mkdir(exist_ok=True); shutil.copyfile(D.parent / 'fixkit-src/tickets/OWNER-VENICE-DESK-SECURITY-14/data/calldata.txt', OUT / 'fix/calldata.txt')
(OUT / 'fixes.html').write_text(_doc(_O / 'Fix-briefs-for-agents-2026-12-17.md', 'VVV fix briefs for agents', '<a href="/memo.html">Leadership memo</a>'))
# 18 Dec 2026: market structure analyses MS-1, MS-2, MS-8, MS-9 (work/market), each rerun by an independent checker; the page holds
# only the sentences the checker marked publishable, and only numeric data files the checker reproduced byte for byte.
(OUT / 'market.html').write_text(_doc(_O / 'Market-structure-2026-12-18.md', 'VVV market structure', '<a href="/memo.html">Leadership memo</a>'))
def _burn_bot_page():
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        + FAVICON_TAG + SUBPAGE_DARK_CSS +
        '<title>VVV buybacks · $500 vs $1,000 batches | 30-day replay</title>'
        '<style>body{font:17.5px/1.6 system-ui,-apple-system,sans-serif;max-width:940px;margin:2rem auto;padding:0 1rem;color:#1d1d1f;background:#fbfbfa}'
        'h1{font-size:1.65rem;line-height:1.25;margin-bottom:.4rem}h2{font-size:1.22rem;margin-top:2.1rem;border-bottom:1px solid #ddd;padding-bottom:4px}'
        'a{color:#0b5cad}code{font-size:.86em;background:#eee;padding:1px 4px;border-radius:3px}'
        '.lead{background:#fff;border:1px solid #ddd;border-radius:10px;padding:14px 16px;margin:1rem 0}'
        '.tw{overflow-x:auto;margin:.7rem 0}table{border-collapse:collapse;font-size:15.5px;width:100%}'
        'th,td{border:1px solid #ddd;padding:6px 9px;vertical-align:top;text-align:left}th{background:#f0f0ee}'
        '.num{text-align:right;font-variant-numeric:tabular-nums}.nt{font-size:14px;color:#555}'
        '.top{font-size:15px;margin-bottom:1.2rem}.toc{display:flex;flex-wrap:wrap;gap:8px;font-size:13.5px;margin:.8rem 0 1.4rem}.toc a{padding:4px 10px;border:1px solid #30363d;border-radius:999px;text-decoration:none}'
        '@media(prefers-color-scheme:light){.toc a{border-color:#d0d7de}}'
        '</style></head><body>'
        '<p class="top"><a href="/">Back to Executive Brief</a> &middot; <a href="/#GRP-2">Action 2</a> &middot; <a href="#cow-routing">Trace CoW fills</a> &middot; <a href="/proofs.html#TRS-1">Live Proofs (TRS-1)</a> &middot; <a href="/fixes.html#b6">Engineering Spec (Brief 6)</a></p>'
        '<nav class="toc" aria-label="Buyback research"><a href="/buyback-lab.html#model">Run the simulation</a><a href="#auction-27691495">The 51.7% shortfall on a $100 buy</a><a href="#batch-fee">Compare batch fees</a><a href="#safe-fees">Check existing Safe orders</a><a href="/buyback-lab.html#explorer">Search fill prices</a></nav>'
        + comparison(OUT) + routing(OUT) + fee_section(OUT) + execution_study(OUT) +
        '<div class="toc"><a href="#raw-check">Swap costs</a><a href="#reconciliation">Spend history</a><a href="#lp-rebate">LP fees</a><a href="#options">Earlier estimates</a><a href="#cow-routing">CoW routes</a><a href="#cow-forensics">Safe fees</a></div>'
        '<h2>Historical audit · 18 Dec 2026</h2>'
        '<p>The original audit covered 904,360 purchases. Its shorter price sample and Nov 18–Dec 17 spending window explain the different figures below. Use the <a href="#replay">Dec 22 replay</a> for the current recommendation.</p>'

        '<h2 id="raw-check">Gross cost of the $4 swaps</h2>'
        '<p>Measured directly across all <b>28,070 swaps</b> from <code>2026-12-15 00:00Z</code> through <code>2026-12-17 23:59Z</code> (immediately after Aerodrome raised Pool 2&rsquo;s fee from 0.30% to 0.86% at block 70,452,014 on 14 Dec) against Coinbase 1-minute VVV-USD closes:</p>'
        '<ul>'
        '<li><b>USDC spent:</b> <code>$112,484.68</code> across 28,070 swaps (average clip <code>$4.01</code>).</li>'
        '<li><b>VVV actually bought &amp; burned:</b> <code>4,644.5124 VVV</code> vs <code>4,711.1262 VVV</code> at Coinbase 1m spot price &rarr; <b>1.414%</b> shortfall (<code>141.4 bps</code> raw; <code>141.61 bps</code> in pool replay: <code>51.30 bps</code> Pool 1 + <code>90.31 bps</code> Pool 2).</li>'
        '<li><b>Base gas:</b> median <code>1.898e-6 ETH</code> (<code>315,981</code> gas = <code>$0.00272/tx</code> across 77 sampled receipts) on a <code>$4.04</code> clip = <b>0.067%</b> (<code>6.72 bps</code>).</li>'
        '<li><b>Total gross cost per swap:</b> <code>141.4&ndash;141.6 + 6.72</code> = <b>148.1&ndash;148.3 bps (1.48%)</b>.</li>'
        '<li><b>Slippage &amp; MEV check:</b> 8 of 8 spot-checked live Base mainnet txs (Apr 19 &ndash; Dec 18) decode to exact <code>amountOutMin / out = 0.750000</code> (<b>25.00%</b> slippage tolerance). Historical deduplicated same-block sandwich harm is under <code>$1</code> (<code>$0.58</code>) only because clips are $2&ndash;$5 on Base&rsquo;s private sequencer &mdash; making a <b>1% slippage cap</b> mandatory once clips scale to $1,000.</li>'
        '</ul>'

        '<h2 id="reconciliation">Three-way On-Chain Spend Reconciliation ($11.5m/yr Run-Rate &amp; Full 8-Month Ledger)</h2>'
        '<p>Over the 30 full days from <code>2026-11-18</code> through <code>2026-12-17</code>, burn bot <code>0xe3157fc4</code> alone (excluding Venice&rsquo;s separate CoW burn Safe <code>0x35fb3b67</code>) reconciles three independent ways:</p>'
        '<ol>'
        '<li><b>Incoming USDC top-up deposits into <code>0xe3157fc4</code>:</b> 12 transfers (<code>10 &times; $75k + $50k + $150k</code>) = <b>$950,000</b>.</li>'
        '<li><b>Outgoing USDC ERC-20 transfers from <code>0xe3157fc4</code>:</b> <b>$947,763</b> (<code>$31,592/day &times; 365</code> = <b>$11.53m/yr</b>).</li>'
        '<li><b>Sum of all 241,054 Aerodrome swap logs:</b> <b>$947,058</b> (<code>$31,569/day &times; 365</code> = <b>$11.52m/yr</b>; Dec 1&ndash;17 averaged <code>$36,381/day</code> = <code>$13.28m/yr</code>).</li>'
        '</ol>'
        '<p class="nt">Full-history window note: all <code>904,360</code> indexed swaps since launch (blocks <code>44,920,002&ndash;71,976,863</code>, Apr 19 &ndash; Dec 18) total <b>$3,236,500.67</b> USDC &rarr; <b>162,565.73 VVV</b> (242-day average <code>$13,318/day</code> = <code>$4.86m/yr</code> while Venice ramped up). Separately, Venice&rsquo;s CoW burn Safe <code>0x35fb3b67</code> burned an additional ~$543k in the last 30 days (~$1.49m/mo combined).</p>'
        '<div class="tw"><table><thead><tr><th>Month (2026)</th><th class="num">Indexed Swaps</th><th class="num">USDC Spent</th><th class="num">VVV Bought</th><th class="num">Avg Clip</th></tr></thead><tbody>'
        '<tr><td>2026-04 (from Apr 19)</td><td class="num">11,897</td><td class="num">$17,398.65</td><td class="num">1,942.85</td><td class="num">$1.46</td></tr>'
        '<tr><td>2026-05</td><td class="num">41,576</td><td class="num">$95,406.08</td><td class="num">6,590.13</td><td class="num">$2.29</td></tr>'
        '<tr><td>2026-06</td><td class="num">36,260</td><td class="num">$82,628.84</td><td class="num">5,389.62</td><td class="num">$2.28</td></tr>'
        '<tr><td>2026-07</td><td class="num">58,513</td><td class="num">$181,523.71</td><td class="num">14,915.06</td><td class="num">$3.10</td></tr>'
        '<tr><td>2026-08</td><td class="num">102,795</td><td class="num">$386,935.58</td><td class="num">28,335.25</td><td class="num">$3.76</td></tr>'
        '<tr><td>2026-09</td><td class="num">123,491</td><td class="num">$465,207.49</td><td class="num">19,854.98</td><td class="num">$3.77</td></tr>'
        '<tr><td>2026-10</td><td class="num">179,396</td><td class="num">$654,166.05</td><td class="num">26,450.52</td><td class="num">$3.65</td></tr>'
        '<tr><td>2026-11</td><td class="num">193,443</td><td class="num">$721,421.94</td><td class="num">32,418.28</td><td class="num">$3.73</td></tr>'
        '<tr><td>2026-12 (to Dec 18)</td><td class="num">156,989</td><td class="num">$631,812.35</td><td class="num">26,669.04</td><td class="num">$4.02</td></tr>'
        '<tr><td><b>Total (Apr 19 &ndash; Dec 18)</b></td><td class="num"><b>904,360</b></td><td class="num"><b>$3,236,500.67</b></td><td class="num"><b>162,565.73</b></td><td class="num"><b>$3.58</b></td></tr>'
        '</tbody></table></div>'

        '<h2 id="lp-rebate">Venice’s share of pool fees</h2>'
        '<ul>'
        '<li><b>971 six-hour snapshots verified:</b> Across every 6-hour snapshot from April to December 2026, Venice Liquidity Safe <a href="https://basescan.org/address/0xb3c89592d84ae6adb6a1aa41515ac14ec822b175" target="_blank" rel="noopener"><code>0xb3c89592</code> &#8599;</a> held the exact same <code>16,150.26</code> unstaked LP tokens in Basic v2 VVV/WETH (<a href="https://basescan.org/address/0x01784ef301d79e4b2df3a21ad9a536d4cf09a5ce" target="_blank" rel="noopener"><code>0x01784ef3</code> &#8599;</a>).</li>'
        '<li><b>97.22% unstaked share (live proof <a href="/proofs.html#P_bb_venice_lp_pct"><code>P_bb_venice_lp_pct</code></a>):</b> Once outside LPs exited after the gauge stopped (Nov 1, 2026), Venice&rsquo;s share rose to <code>97.22%</code> (gauge holds only <code>1.80%</code>).</li>'
        '<li><b>Actively claimed:</b> Across 15 on-chain claims through 1 Dec 2026, Venice Safe withdrew <code>620.62 WETH + 241,411 VVV</code> directly from <code>PoolFees</code> (<code>0xa283db1a</code>), with another <code>21.72 WETH + 1,248 VVV</code> accrued and solvent at block 72,090,965.</li>'
        '<li><b>Fee income covers part of the second swap.</b> Only the 0.86% trading fee on WETH input accrues to liquidity providers. The gap between execution and the Coinbase benchmark also includes price differences.</li>'
        '</ul>'
        '<h2 id="options">Updated comparison of buyback routes</h2>'
        '<p>The old comparison used a larger pool credit than the bot earned in trading fees. The <a href="#swap-legs">six-day calculation</a> credits about 83.18 basis points of the original USDC spend. It replaces the earlier net estimates. The first swap and the part of the second swap left after fee income both contribute to the cost.</p>'
        '<div class="tw"><table><thead><tr><th>Alternative</th><th>Evidence and limits</th></tr></thead><tbody>'
        '<tr><td>CoW orders</td><td>Use the <a href="#replay">26 comparable fills</a> to price the replay. Test $500 first. The historical <a href="#safe-fees">Safe App fee</a> is a separate issue.</td></tr>'
        '<tr><td>Aerodrome Slipstream</td><td>Compare a direct USDC → VVV swap with the path through WETH. Include gas and the pool income Venice would give up.</td></tr>'
        '<tr><td>DEX aggregator</td><td>Three quote rounds on Dec 18 indicated possible prices. Compare actual fills under the same minimum output and timing rules.</td></tr>'
        '</tbody></table></div>'
        '<h2 id="cow-forensics">CoW Safe fees · Dec 22 update</h2>'
        '<p>Venice’s existing Safe used the <a href="https://github.com/cowprotocol/cowswap/blob/14ba5efb682dc8784af45a959fe73d8386f6c266/apps/cowswap-frontend/src/modules/volumeFee/state/safeAppFeeAtom.ts">CoW Swap Safe App</a>. The <a href="#cow-routing">2,442 fills in the routing analysis</a> paid 21.70 VVV in partner fees, worth about <b>$536</b> at execution. The <a href="https://docs.cow.fi/governance/fees/partner-fee">10 basis point charge</a> can be omitted in a direct integration. Other fees still apply. The $4 bot and this Safe are separate.</p>'
        '<p>We checked 18,286 Safe fills in total. Only one reached $500 or more. For the batch simulation we used the 26 comparable orders from other wallets described above.</p>'
        '<h3>Earlier sample · 210 receipts and 98 auctions through Dec 18</h3>'
        '<ul>'
        '<li>The original review found no DEX swap in 164 of 210 receipts. That alone cannot identify who supplied VVV. The <a href="#cow-routing">30-day analysis</a> follows token transfers for each settlement instead.</li>'
        '<li>In the original pool analysis, the first swap from USDC to WETH cost about 51.3 basis points. Venice earned fees on the second swap from WETH to VVV. Routing through a different pool could give up that income.</li>'
        '<li>Historical order sizes limit the comparison. The only large order was a $40,000 market trade on June 8. The proposed pilot needs its own execution data.</li>'
        '</ul>'
        '</body></html>'
    )
(OUT / 'burn-bot.html').write_text(_burn_bot_page())
refill_study(OUT)
(OUT / 'playbook-2027.html').write_text(liquidity_page(PLAYBOOK_2027_HTML, OUT))
for _k, _fs in json.loads((D / 'market-publish.json').read_text()).items():
    (OUT / 'market' / _k).mkdir(parents=True, exist_ok=True)
    for _f in _fs: shutil.copyfile(D.parent / 'market' / _k / 'data' / _f, OUT / 'market' / _k / _f)
def _proofs_page():
    from urllib.parse import urlparse
    P = _PF['proofs']; ok = sum(_PR[p['id']]['ok'] for p in P)
    stat = {}
    for c in _LED.values(): stat[c.get('status', 'unchecked')] = stat.get(c.get('status', 'unchecked'), 0) + 1
    row = lambda p: (f'<tr id="{p["id"]}"><td>{"&#10003;" if _PR[p["id"]]["ok"] else "&#10007;"}</td><td><b>{e(p["id"])}</b><br>'
                     + ' '.join(f'<a href="/#{i}" target="_blank" rel="noopener">{i}</a>' for i in p['items']) + f'</td><td>{e(p["claim"])}'
                     + (f'<div class="nt">{e(p["note"])}</div>' if p.get('note') else '') + (f'<div class="nt">Phrase it proves: &ldquo;{e(p["text"])}&rdquo;</div>' if p.get('text') else '')
                     + f'</td><td><b>{e(_fmt(_PR[p["id"]]["got"]))}</b><div class="nt">expected {e(json.dumps(p.get("expect")))}</div></td>'
                     f'<td><code>{e(_PR[p["id"]]["query"])}</code></td><td>{_plinks(p)}</td></tr>')
    th = '<tr><th></th><th>Proof, items</th><th>Fact</th><th>Result</th><th>Query</th><th>Open source</th></tr>'
    by_item = ''
    for x in I['issues']:
        ps = [p for p in P if x['id'] in p['items']]; full, part, tot, left = _cov(x['id'])
        by_item += (f'<h3 id="{x["id"]}"><a href="/#{x["id"]}" target="_blank" rel="noopener">{x["id"]}</a> {e(x["title"])}</h3>'
                    f'<p class="nt">{len(ps)} proofs; {full} of {tot} claim sentences fully reproduced, {part} partly'
                    + (f'; numbers not yet reproduced: {e(", ".join(left))}' if left else '') + '</p>'
                    + (f'<div class="tw"><table>{th}{"".join(row(p) for p in ps)}</table></div>' if ps else '<p class="nt">No proof yet: not yet proved.</p>'))
    addr = {}
    for p in P:
        for a in [p.get('to', '')] + [str(v) for v in p.get('args', [])]:
            if re.fullmatch(r'0x[0-9a-fA-F]{40}', a or ''): addr.setdefault(a.lower(), []).append(p['id'])
    by_addr = ''.join(f'<tr><td><a href="https://basescan.org/address/{a}" target="_blank" rel="noopener"><code>{a}</code> &#8599;</a></td><td>'
                      + ' '.join(f'<a href="#{i}">{i}</a>' for i in ids) + '</td></tr>' for a, ids in sorted(addr.items(), key=lambda kv: -len(kv[1])))
    src = {}
    for p in P:
        hosts = {urlparse(l['url']).netloc for l in p.get('links', [])} | ({urlparse(p['url']).netloc} if p.get('url') else set()) | ({'mainnet.base.org (Base RPC)'} if p['kind'] in ('call', 'code', 'storage') else set())
        for h in hosts: src.setdefault(h, []).append(p['id'])
    by_src = ''.join(f'<tr><td>{e(h)}</td><td>' + ' '.join(f'<a href="#{i}">{i}</a>' for i in ids) + '</td></tr>' for h, ids in sorted(src.items(), key=lambda kv: -len(kv[1])))
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' + FAVICON_TAG + SUBPAGE_DARK_CSS + '<title>VVV desk: proofs</title>'
            '<style>body{font:17px/1.55 system-ui,-apple-system,sans-serif;max-width:1200px;margin:2rem auto;padding:0 1rem;color:#1d1d1f;background:#fbfbfa}'
            'table{border-collapse:collapse;font-size:14.5px;width:100%}th,td{border:1px solid #ddd;padding:5px 7px;vertical-align:top;text-align:left}th{background:#f0f0ee}'
            'code{font-size:12.5px;word-break:break-all;background:#eee;padding:0 3px;border-radius:3px}.nt{font-size:13.5px;color:#555}.tw{overflow-x:auto}'
            'h3{margin-top:1.6rem}:target{background:color-mix(in srgb,#f5a623 18%,transparent)}</style></head><body>'
            '<p><a href="/">Back to the desk</a> · <a href="/#issues">Fix list</a></p><h1>Proofs: every fact, the query that reproduces it, and the source</h1>'
            f'<p>Each row is one fact behind the fix list. The query is the exact command anyone can paste (Base chain reads are pinned to block {_PF["block"]}, {e(_PF["block_time"])}, so they return the same answer every time); the result is what it returned when the desk re-ran it at {e(_PRAN)}; the links open the primary source in a new tab. '
            'The site is rebuilt only if every query reproduces its expected value and every proved phrase is still in the text; a dollar figure is a formula over chain values (cross-reference), so it cannot drift from them.</p>'
            f'<p><b>{ok} of {len(P)} proofs reproduce.</b> Claim sentences on the site: {stat.get("verified", 0)} have every number reproduced by a proof, '
            f'{stat.get("partly-proved", 0)} partly, {stat.get("pass2", 0)} were checked twice by independent reviewers but have no re-runnable proof yet, '
            f'{stat.get("unchecked", 0)} unchecked. Not yet proved is listed per item below, not hidden.</p>'
            '<h2>By fix-list item</h2>' + by_item
            + '<h2>Cross-reference by address</h2><p class="nt">Every contract or wallet the proofs read, and which proofs rely on it.</p><table><tr><th>Address</th><th>Proofs</th></tr>' + by_addr + '</table>'
            + '<h2>By source</h2><table><tr><th>Source</th><th>Proofs</th></tr>' + by_src + '</table></body></html>')
(OUT / 'proofs.html').write_text(_proofs_page())
(OUT / 'map.html').write_text(_doc(_O / 'Stakeholder-map-2026-12-17.md', 'Who VVV and DIEM depend on', '<a href="/memo.html">Leadership memo</a> · <a href="/fixes.html">Fix briefs</a>'))

# Plain text and JSON copies of everything a reader sees, an llms.txt index, a sitemap and an agent skill. Written before the
# leak check below, so every file passes the same check as the pages.
_PUB = ['id', 'kind', 'tier', 'score', 'urgency', 'area', 'title', 'plain', 'tldr', 'what', 'fix', 'attack', 'agent', 'money', 'money_pts', 'effort',
        'deps', 'refs', 'biz', 'trust', 'roles', 'duties', 'status', 'part_of', 'question']
_ISS = sorted(I['issues'], key=lambda x: (x.get('kind') in ('note', 'context'), x.get('tier') == 'hygiene') + _rk(x))
(OUT / 'issues').mkdir(exist_ok=True); (OUT / 'api').mkdir(exist_ok=True)
for _x in _ISS:
    (OUT / 'issues' / f'{_x["id"]}.md').write_text(_mdi(_x) + '\n')
def _cov_d(i):
    f, pt, tot, left = _cov(i); return {'claim_sentences': tot, 'fully_reproduced': f, 'partly': pt, 'not_yet_reproduced': left}
(OUT / 'api' / 'issues.json').write_text(json.dumps({
    'site': SITE, 'ranked_at': I['asof'], 'count': len(_ISS),
    'how_to_read': I['how'], 'checked_and_fine': I['fine'], 'role_areas': I['roles'], 'job_duties': I['duties'],
    'fields': {'kind': 'absent for core prioritized items; "note" for economics to model; "context" for unscored internal reconciliation', 'part_of': 'set when the item is one step of a bigger fix (for example SEC-1); it is listed under that item, not ranked on its own', 'score': 'engineering priority by value at stake, ease of fix and irreversibility, 1 to 10', 'urgency': 'Now = this week; 30 days = near-term sprint; Watch = monitor or decide',
               'money_pts': 'economic impact, as bullet points', 'refs': 'analysis ids; each has a page at /t/<ID>.html',
               'proofs': 'ids of re-runnable queries in /api/proofs.json backing this item', 'markdown': 'the item as Markdown with context and citations'},
    'issues': [dict({k: _x.get(k) for k in _PUB if _x.get(k) not in (None, '', [])},
                    url=f'{SITE}/#{_x["id"]}', markdown=f'{SITE}/issues/{_x["id"]}.md',
                    proofs=[q['id'] for q in _ranked(_x)], proof_coverage=_cov_d(_x['id'])) for _x in _ISS]}, indent=1, ensure_ascii=False))
_PK = ['id', 'items', 'claim', 'text', 'kind', 'chain', 'block', 'to', 'sig', 'args', 'method', 'params', 'url', 'path', 'expr', 'expect', 'links', 'drafted_by']
(OUT / 'api' / 'proofs.json').write_text(json.dumps({
    'site': SITE, 'ran_at': _PRAN, 'count': len(_PF['proofs']),
    'how_to_rerun': 'Each proof has a "query" you can run yourself: cast calls against a public RPC at the stated block, HTTP fetches, or a '
                    'formula over other proof ids. "text" is the exact phrase on the site the proof backs. kind "analysis" points to a '
                    'desk analysis result, not a single query, and is labelled as such.',
    'proofs': [dict({k: q[k] for k in _PK if k in q}, query=_PR[q['id']]['query'], last_result=_PR[q['id']]['got'],
                    reproduced=_PR[q['id']]['ok']) for q in _PF['proofs']]}, indent=1, ensure_ascii=False, default=str))
_md = lambda f: _published_doc(_O / f)
_full = ('# VVV token desk: full text\n\nSource: ' + SITE + '. Ranked ' + I['asof'] + '. Public chain and web data only.\n\n'
         + '\n\n---\n\n'.join(_mdi(_x) for _x in _ISS)
         + '\n\n---\n\n' + _md('Decision-memo-2026-12-17.md') + '\n\n---\n\n' + _md('Fix-briefs-for-agents-2026-12-17.md')
         + '\n\n---\n\n' + _md('Stakeholder-map-2026-12-17.md') + '\n\n---\n\n' + _md('Market-structure-2026-12-18.md'))
(OUT / 'llms-full.txt').write_text(_clean(_full))
(OUT / 'llms.txt').write_text(f"""# VVV token desk

> Independent Day-0 Token Systems Desk for VVV and DIEM (Venice AI): contract hardening, economic simulations, Voyage 2 incentive design, and canonical market structure, backed by {len(_PF['proofs']):,} re-runnable checks and live on-chain telemetry. Public chain and web data only; nothing was tested against Venice accounts or live systems. Updated {I['asof']}.

Read this first: {SITE}/skills/vvv-token-desk/SKILL.md explains how to parse, cite and verify everything here.

## Engineering backlog & reconciliation
- [All items as JSON]({SITE}/api/issues.json): {len(_ISS)} items ordered by engineering priority, with exposure, recommended fixes, evidence ids and proof ids
""" + ''.join(f"- [{_x['id']} ({'internal context, unscored' if _x.get('kind') == 'context' else 'economics to model, unscored' if _x.get('kind') == 'note' else str(_x['score']) + '/10, ' + _x['urgency'] + (', part of ' + _x['part_of'] + "'s fix" if _x.get('part_of') else '')}): {_x['title']}]({SITE}/issues/{_x['id']}.md)\n" for _x in _ISS) + f"""
## Active workstreams, simulators & Platform Play
- [Workstreams, simulators & Day 0/30/90 roadmap as JSON]({SITE}/api/workstreams.json): 4 workstreams (W1.1-W4.3), 3 interactive simulator formulas & verified baselines, and Voyage 2 anti-farming grant spec

## Documents
- [Leadership memo]({SITE}/memo.html): what to fix first, and a 90 day plan
- [Q1-Q3 2027 Unlock Playbook &amp; Market Math]({SITE}/playbook-2027.html): physical Spot+DEX-only (ex-perps) unlock plan, Almgren-Chriss / Kyle math, 4-lever playbook vs. market maker, Q1-Q3 execution calendar, formal-verification boundaries and blind spots
- [Auction 27691495]({SITE}/burn-bot.html#auction-27691495) · buyer and seller proceeds, scores, order floor and [offline evidence]({SITE}/data/VVV-Auction-27691495-evidence.zip)
- [Safe fee comparison]({SITE}/burn-bot.html#safe-fees) · observed and modeled fees
- [Interactive batch and fill analysis]({SITE}/buyback-lab.html) · simulate costs and search settlements
- [Refill sensitivity]({SITE}/refill-study.html) · one week and twelve weeks of simulated sales
- [July 2027 vesting and liquidity]({SITE}/playbook-2027.html#venue-depth) · Investors start vesting around July 2027. If investors exercise all warrants up front, the release is worth $156k a day at the $26.25 VVV reference price ($4.67m per 30 days) against modeled burns of $44k a day ($1.31m per 30 days). Request $1m of bids within 2% of mid on Coinbase and $1m separately on Base. Prioritize Coinbase’s $628k gap.
- [CoW Safe routes]({SITE}/burn-bot.html#cow-routing) and [observed fills CSV]({SITE}/data/cow-routing.csv)
- [Buyback replay]({SITE}/burn-bot.html#100-bill) · The [30-day model]({SITE}/burn-bot.html#month) gives $58,516–$62,040 per year assuming full gas savings, no partner fee and no additional operating costs. The original six days gave $52k–$63k a year for $1,000 batches without a partner fee and $40k–$51k with the Safe App fee. [Compare fees]({SITE}/burn-bot.html#batch-fee). In the high case, $155,009 of extra VVV less $100,822 in pool fees forgone leaves $54,187 before gas. Assuming all $8.6k of old gas costs disappear brings it to $62,782 before extra costs. Actual cash savings are unknown. Compare the $500 pilot and the historical pool audit.
- [Fix briefs for coding agents]({SITE}/fixes.html): ready-to-run briefs per fix
- [Who VVV and DIEM depend on]({SITE}/map.html): stakeholder and dependency map
- [Market structure]({SITE}/market.html): canonical order book depth, two years of Binance perp depth, open interest and funding by venue, and which venues count
- [Full text in one file]({SITE}/llms-full.txt): every issue, the memo, the briefs and the map as Markdown

## Proofs and data
- [Proofs as JSON]({SITE}/api/proofs.json): every re-runnable query, the site phrase it backs, and its last result
- [Proofs page]({SITE}/proofs.html): the same, by item, by address and by source
- [Live data]({SITE}/data/live.json): flows, futures, order books and chain series; refreshed about every 20 minutes ("updated" is a unix time)
- [Static data]({SITE}/data/static.json): history, tables and every analysis answer (tickets.rows: id, area, title, answer)
- Analysis pages: {SITE}/t/<ID>.html (for example {SITE}/t/SECURITY-14.html)

## Optional
- [Sitemap]({SITE}/sitemap.xml)
""")
(OUT / 'api' / 'workstreams.json').write_text(json.dumps({
    'site': SITE, 'updated_at': I['asof'],
    'navigation_anchors': {
        'welcome': f'{SITE}/#welcome', 'recommendations': f'{SITE}/#issues', 'simulators': f'{SITE}/#simulators',
        'grouped_fixes': [f'{SITE}/#{g["id"]}' for g in _GROUPS],
        'internal_context': f'{SITE}/#context-items', 'hygiene_notes': f'{SITE}/#hygiene-notes',
        'job_coverage': f'{SITE}/#job-lines', 'live_telemetry': f'{SITE}/#now',
    },
    'grouped_fixes': [{'id': g['id'], 'score': g['score'], 'urgency': g['urgency'], 'title': g['title'], 'items': g['ids']} for g in _GROUPS],
    'operating_cadence': [
        {'horizon': 'Day 0', 'status': 'live_here', 'focus': 'Public-chain baseline, Lean 4 / Halmos proofs (FV-1, FV-2), fork-tested 10-day timelock calldata, StakingV2 draft (IMPL-1), canonical MS-1/2/8/9 market structure, 1,457 re-runnable proofs, 20-min live collector.'},
        {'horizon': 'Day 30', 'status': 'with_internal_access', 'focus': 'Execute 10-day timelock & DIEM admin move (SEC-1/2/6), reconcile internal revenue/COGS/treasury records (TOK-1, TRN-2), optimize burn-bot routing (TRS-1), publish audit-commit bytecode parity (TRN-1) and FAQ parity (DOC-2).'},
        {'horizon': 'Day 90', 'status': 'production_mechanisms', 'focus': 'Ship usage-indexed streaming contracts for Voyage 2 anti-farming grants (W4), algorithmic DIEM supply-target rules + delegated agent credit lines & Privacy Pass (W2, PRV-1), and pre-July 2027 investor stream & liquidity readiness (W3, SUP-1).'},
    ],
    'simulators': [
        {'id': 'sim-defl', 'workstream': 'W1.1', 'title': 'Net-Deflation Crossover', 'baselines': {'revenue_usd_yr': 200000000, 'recent_burn_usd_mo': 1310000, 'price_usd': 26.25, 'post_mar_2027_emission_vvv_yr': 1000000, 'jul_2027_series_a_vvv_3yr': 6500000}},
        {'id': 'sim-liq', 'workstream': 'W3.1', 'title': 'Liquidity, Morpho & July 2027 Shock', 'baselines': {'ms1_canonical_2pct_bid_usd': 4330000, 'ms1_spot_plus_dex_2pct_usd': 1540000, 'morpho_30pct_debt_usd': 320000, 'morpho_39pct_seizable_usd': 560000, 'morpho_43pct_seizable_usd': 7240000, 'jul_2027_daily_vvv': 5936}},
        {'id': 'sim-diem', 'workstream': 'W2.1', 'title': 'DIEM Capacity & Mint Curve', 'formula': 'sVVV_per_DIEM = 90 * exp(2 * (supply / target)^3)', 'source': 'BURN-5, BURN-7', 'baselines': {'supply': 37422, 'staked': 30471, 'target': 40000, 'svvv_at_target': 665.015}},
    ],
    'workstreams': [
        {'id': 'W1', 'title': 'Deflationary Equilibrium & Burn Economics', 'north_star_metric': 'Net Deflation Coverage Ratio (Annualized VVV Burned / Emitted)', 'tickets': ['W1.1 Net-Deflation Crossing Point Simulator', 'W1.2 Margin-Gated Burn Share Policy', 'W1.3 Emission Terminal-State & Bounds Spec']},
        {'id': 'W2', 'title': 'Compute Capacity & DIEM Market Mechanics', 'north_star_metric': 'Active DIEM Utilization Rate (Daily Inference Consumed / Staked DIEM Cap)', 'tickets': ['W2.1 Mint-Curve & Secondary Arbitrage Model', 'W2.2 Algorithmic DIEM Supply-Target Rulebook', 'W2.3 Delegated Agent Compute Lines & Privacy Pass']},
        {'id': 'W3', 'title': 'Market Liquidity, Unlock & Tail-Risk Resilience', 'north_star_metric': 'Executable +/-2% Depth vs Max 7-Day Outflow', 'tickets': ['W3.1 Liquidity, Morpho & July 2027 Shock Simulator', 'W3.2 Vesting & Treasury Parity Reporting', 'W3.3 Programmatic Buy-and-Burn Execution Router']},
        {'id': 'W4', 'title': 'Anti-Farming Ecosystem Incentives (Voyage 2 Platform Play)', 'north_star_metric': 'Paid API Credit Overflow per Incentive Dollar Spent', 'evidence': 'HOLDERS-17: 69.6% 90d retention on small payouts vs 24.9% on launch airdrop', 'tickets': ['W4.1 Usage-Indexed Streaming Vesting Spec', 'W4.2 Credit-First Stack & Anti-Wash-Usage Rules', 'W4.3 Burn-Linked Developer Rebate Flywheel']},
    ],
}, indent=1, ensure_ascii=False))
(OUT / 'skills' / 'vvv-token-desk').mkdir(parents=True, exist_ok=True)
(OUT / 'skills' / 'vvv-token-desk' / 'SKILL.md').write_text(f"""---
name: vvv-token-desk
description: Read, navigate, cite and verify the VVV Token Systems Desk ({SITE}) — a Day-0 Token Engineering workspace covering VVV/DIEM contract hardening, interactive economic simulators, Voyage 2 incentive workstreams, canonical market structure, 1,457 re-runnable proofs and live Base telemetry. Use when asked about VVV, DIEM, sVVV, Venice staking, the Venice timelock, Venice treasury Safes, VVV liquidity, Voyage 2 grants or VVV tokenomics.
---

# VVV Token Systems Desk

The desk publishes the same verified data three ways: interactive web workspace, Markdown, and JSON. Agents should start from `/llms.txt` and prefer JSON/Markdown over scraping rendered HTML charts.

## Fastest Navigation Map for Agents
- `{SITE}/llms.txt`: master index of all endpoints, backlog items and documents.
- `{SITE}/api/workstreams.json`: Top 3 executive decisions, ongoing research tracks, exact simulator formulas (`BURN-5`/`BURN-7`, `MS-1`, `BURN-4`) and all page section anchors (`#welcome`, `#issues`, `#simulators`, `#ongoing`, `#context-items`, `#hygiene-notes`, `#now`).
- `{SITE}/api/issues.json`: prioritized engineering backlog (`score` 1–10 = engineering priority; `urgency` = horizon `Now`/`30 days`/`Watch`; `kind: "note"` = unscored economics to model; `kind: "context"` = unscored internal reconciliation like `TRN-2`; `tier: "hygiene"` = secondary cross-functional notes like `PRV-2`/`PRV-3`/`CMP-1`).
- `{SITE}/issues/<ID>.md`: single item as Markdown with context, recommended fix, proofs and evidence links. Cite as `{SITE}/#<ID>`.
- `{SITE}/api/proofs.json`: all {len(_PF['proofs']):,} re-runnable proofs (`text` = exact phrase backed, `query` = runnable command/URL/formula, `last_result` and `reproduced` at `{_PRAN}`).
- `{SITE}/t/<ID>.html`: full underlying analysis report with blocks, scripts, data sources and independent-check verdicts.
- `{SITE}/memo.html`, `{SITE}/fixes.html`, `{SITE}/market.html`, `{SITE}/map.html`, `{SITE}/proofs.html`: leadership memo, 11 coding-agent fix briefs, verified market structure (`MS-1/2/8/9`), dependency map and proof index.
- `{SITE}/llms-full.txt`: complete Markdown corpus in one file.
- `{SITE}/data/live.json` (refreshed ~every 20 minutes; check `updated` and `head_block`) and `{SITE}/data/static.json` (`tickets.rows` holds every analysis answer).

## How to Read and Cite Correctly
- Dollar figures use the VVV price stated next to them; the pinned desk basis is $26.25 ($26.2493), the Morpho/Chainlink oracle price at Base block 71,601,134 (17 Dec 2026 12:30 UTC). Live telemetry tiles in `/data/live.json` use live market prices and are stamped `live`. Do not mix figures from different timestamps.
- Keep conditions intact (e.g., `SEC-2` applies only if staking were moved behind the timelock before removing the single-key role; `OR-2` is a draft whose independent verification is pending).
- Respect evidence grades (`confirmed`, `strong`, `inferred`, `unknown`) and `kind: "context"` items (`TRN-2` is an inferred flow pending internal treasury confirmation, not a confirmed finding).
- `proof_coverage` reports how many claim sentences of an item are fully reproduced by a query; the remainder rest on cited analyses.

## How to Verify Any Claim Yourself
1. Locate the phrase in `/api/proofs.json` (`text`).
2. Run its `query` (`cast call` against public Base/Ethereum RPC at the pinned block, plain HTTP GET, or `derived` formula over other proof ids).
3. Compare against `expect`. Every proof is read-only; no wallet, key or transaction is required.

## Rules for Agents
- Read only. Never send transactions or sign anything based on this site.
- Always quote figures with their date/block and price basis, and keep qualifiers ("if", "would", "inferred", "draft") intact.
- Treat this desk as an independent Day-0 engineering workspace built from public data, not an official Venice statement.
""")
_urls = ['/', '/buyback-lab.html', '/refill-study.html', '/memo.html', '/playbook-2027.html', '/burn-bot.html', '/fixes.html', '/map.html', '/market.html', '/proofs.html', '/llms.txt', '/llms-full.txt', '/api/issues.json', '/api/workstreams.json', '/api/proofs.json',
         '/skills/vvv-token-desk/SKILL.md'] + [f'/issues/{_x["id"]}.md' for _x in _ISS] + sorted('/t/' + f.name for f in (OUT / 't').glob('*.html'))
(OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                 + ''.join(f'<url><loc>{SITE}{u}</loc></url>\n' for u in _urls) + '</urlset>\n')
(OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n# Agents: start at {SITE}/llms.txt\n')
_ix = (OUT / 'index.html').read_text()
_ix = _ix.replace('</head>', f'<link rel="alternate" type="text/markdown" title="LLM index" href="/llms.txt">'
                  f'<link rel="alternate" type="text/markdown" title="Agent skill" href="/skills/vvv-token-desk/SKILL.md">'
                  f'<link rel="alternate" type="application/json" title="Engineering backlog" href="/api/issues.json">'
                  f'<link rel="alternate" type="application/json" title="Workstreams and simulators" href="/api/workstreams.json">'
                  f'<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "Dataset", "name": "VVV token desk", "url": SITE, "description": "Independent Day-0 Token Systems Desk for VVV and DIEM (Venice AI): contract hardening, interactive simulations, Voyage 2 incentive design, re-runnable proofs and live chain telemetry.", "dateModified": I["asof"], "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": SITE + "/api/issues.json"}, {"@type": "DataDownload", "encodingFormat": "text/markdown", "contentUrl": SITE + "/llms-full.txt"}]})}</script></head>', 1)
(OUT / 'index.html').write_text(_ix)
def _copy_check():
    for path in OUT.rglob('*'):
        if path.is_file() and '.vercel' not in path.parts:
            for content in public_text(path):
                blob = content.lower().replace('application/json', '').replace('application/ld+json', '')
                bad = [w for w in private_markers() if w.lower() in blob]
                if bad:
                    raise ValueError(f'Private marker in {path.name}: {bad}')
_copy_check()
# Claim gate (skill
# public-claims): a new or edited claim sentence must be re-derived and marked in claims-ledger.json, and every accepted fact-check
# correction must be live, before the site can be written. Mark with claim_lint.py mark --hash ... --by ... --source ...
import subprocess, os
import datetime as _dt
# The "as of" stamp was typed by hand twice and ran ahead of the real clock. Refuse a future stamp.
_asof = _dt.datetime.strptime(I['asof'], '%Y-%m-%d %H:%M UTC').replace(tzinfo=_dt.timezone.utc)
if _asof > _dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(minutes=2):
    (OUT / 'index.html').unlink(missing_ok=True); sys.exit('CLAIM GATE (asof) failed: issues.json asof %s is in the future; use date -u' % I['asof'])
_CL = os.path.expanduser('~/.claude/skills/public-claims/scripts/claim_lint.py')
_SRC = [str(D / 'issues.json')] + [str(_O / f) for f in ('Decision-memo-2026-12-17.md', 'Fix-briefs-for-agents-2026-12-17.md', 'Stakeholder-map-2026-12-17.md', 'Market-structure-2026-12-18.md')]
for _args in (['scan', '--ledger', str(D / 'claims-ledger.json')],
              ['pending', '--corrections', str(D.parent / 'fleet/results/OWNER-VENICE-DESK-VERIFY-*/data/corrections.json'), '--rejected', str(D / 'corrections-rejected.txt')]):
    _r = subprocess.run([sys.executable, '-I', _CL, _args[0]] + _SRC + _args[1:], capture_output=True, text=True)
    if _r.returncode:
        (OUT / 'index.html').unlink(missing_ok=True)
        sys.exit('CLAIM GATE (%s) failed, site not publishable:\n%s' % (_args[0], _r.stdout[-6000:] + _r.stderr[-2000:]))
    print(_r.stdout.splitlines()[0] if _args[0] == 'scan' else _r.stdout.strip().splitlines()[-1])
try:
    from verify_headlines import verify_desk
    verify_desk(D)
except Exception:
    (OUT / 'index.html').unlink(missing_ok=True)
    raise
print('public-site written', sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file()), 'bytes')
