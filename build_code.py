"""Code pages for the desk: every script that produces a number on the page, browsable like a repository
(file list, line numbers, links to a line or a function, raw file, SHA-256). No external host.
usage: python3 -I build_code.py <out dir> [--public]    (--public generalises market maker explorer labels)"""
import sys, re, html, hashlib, json, time, pathlib

D = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1]).resolve() / 'code'
PUBLIC = '--public' in sys.argv
FILES = [('collector.py', 'Live collector: chain events, contract state, futures, order books, Morpho loans. Writes data/live.json every minute.'),
         ('labels.json', 'Wallet labels the collector uses to classify transfers (exchange, DEX pool, vesting, Venice, lending).'),
         ('build_labels.py', 'Builds labels.json from explorer labels and on-chain reads.'),
         ('holders_hist.py', 'Monthly balances of the largest holders and stakers.'),
         ('venues_fetch.py', 'Daily volume by venue, fetched from public market APIs.'),
         ('venues_build.py', 'Aggregates the daily venue volumes into the markets charts.')]
GEN = re.compile(r'Wintermute(\s*\d+)?')

CSS = """:root{color-scheme:dark;--bg:#0d1117;--panel:#161b22;--line:#30363d;--ink:#e6edf3;--ink2:#8b949e;--acc:#58a6ff;--hl:#bb800926}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
.top{padding:16px 32px;border-bottom:1px solid var(--line);display:flex;gap:12px;align-items:center}.top b{font-size:16px}
.wrap{max-width:1180px;margin:24px auto;padding:0 24px}.box{border:1px solid var(--line);border-radius:6px;overflow:hidden;margin-bottom:24px}
.bh{background:var(--panel);padding:10px 16px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;color:var(--ink2);font-size:13px}
table.files{width:100%;border-collapse:collapse}table.files td{padding:8px 16px;border-top:1px solid var(--line);vertical-align:top}table.files tr:first-child td{border-top:0}
table.files td.h{font:12px ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--ink2);white-space:nowrap}
.readme{padding:16px 24px}.readme code{background:var(--panel);padding:1px 5px;border-radius:4px}
table.src{border-collapse:collapse;width:100%;font:12px/20px ui-monospace,SFMono-Regular,Menlo,monospace}
table.src td.n{width:1%;min-width:50px;padding:0 10px;text-align:right;color:var(--ink2);user-select:none;vertical-align:top}table.src td.n a{color:inherit}
table.src td.c{padding:0 16px;white-space:pre;tab-size:4}table.src tr:target,table.src tr.hl{background:var(--hl)}
.cm{color:#8b949e}.st{color:#a5d6ff}.kw{color:#ff7b72}.fn{color:#d2a8ff}.scroll{overflow-x:auto}"""

def hl_py(line):
    out, i = [], 0
    for m in re.finditer(r"(#.*$)|('(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\")|\b(def|return|import|from|for|in|if|elif|else|try|except|while|with|as|lambda|not|and|or|is|None|True|False|class|raise|continue|break|global)\b", line):
        out.append(html.escape(line[i:m.start()]))
        cls = 'cm' if m.group(1) else 'st' if m.group(2) else 'kw'
        out.append(f'<span class="{cls}">{html.escape(m.group(0))}</span>'); i = m.end()
    out.append(html.escape(line[i:]))
    return re.sub(r'(<span class="kw">def</span> )(\w+)', r'\1<span class="fn">\2</span>', ''.join(out))

JS = """function mark(){document.querySelectorAll("tr.hl").forEach(r=>r.classList.remove("hl"));const h=location.hash.slice(1);let a,b;
let m=h.match(/^L(\\d+)(?:-L(\\d+))?$/);if(m){a=+m[1];b=+(m[2]||m[1])}else{const r=document.querySelector('tr[data-def="'+h+'"]');if(!r)return;a=+r.id.slice(1);
const ds=[...document.querySelectorAll("tr[data-def]")].map(x=>+x.id.slice(1)).filter(x=>x>a);const last=document.querySelectorAll("table.src tr").length;b=(ds[0]||last+1)-1}
for(let i=a;i<=b;i++){const r=document.getElementById("L"+i);if(r)r.classList.add("hl")}const f=document.getElementById("L"+a);if(f)f.scrollIntoView({block:"start"});scrollBy(0,-60)}
addEventListener("hashchange",mark);mark()"""

def page(title, body):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><style>{CSS}</style></head><body><div class="top"><a href="../">VVV token desk</a><span>/</span><a href="./"><b>code</b></a>{body[0]}</div><div class="wrap">{body[1]}</div>' + \
        '<script>' + JS + '</script></body></html>'

OUT.mkdir(parents=True, exist_ok=True)
rows = []
for name, about in FILES:
    text = (D / name).read_text()
    if PUBLIC: text = GEN.sub('Market maker (explorer label)', text)
    (OUT / name).write_text(text)
    sha = hashlib.sha256(text.encode()).hexdigest(); lines = text.split('\n')
    if lines and lines[-1] == '': lines.pop()
    defs = {}
    for i, ln in enumerate(lines, 1):
        m = re.match(r'def (\w+)\(', ln)
        if m: defs[m.group(1)] = i
    body = ''.join(f'<tr id="L{i}"{" data-def=" + chr(34) + [k for k, v in defs.items() if v == i][0] + chr(34) if i in defs.values() else ""}><td class="n"><a href="#L{i}">{i}</a></td><td class="c">{hl_py(ln) if name.endswith(".py") else html.escape(ln)}</td></tr>' for i, ln in enumerate(lines, 1))
    fnlist = ' · '.join(f'<a href="#{k}">{k}</a>' for k, v in defs.items())
    (OUT / f'{name}.html').write_text(page(name, (f'<span>/</span><b>{name}</b>',
        f'<p style="color:var(--ink2)">{html.escape(about)}</p><div class="box"><div class="bh"><span>{len(lines)} lines · {len(text.encode()):,} bytes · SHA-256 <code>{sha[:16]}</code></span><span><a href="{name}">Raw</a> · <a href="{name}" download>Download</a></span></div>'
        + (f'<div class="bh" style="justify-content:flex-start">Functions: {fnlist}</div>' if defs else '') + f'<div class="scroll"><table class="src">{body}</table></div></div>')))
    rows.append(f'<tr><td><a href="{name}.html">{name}</a></td><td>{html.escape(about)}</td><td class="h">{len(lines)} lines<br>{sha[:16]}</td></tr>')

readme = ('<p>Every number on the desk comes from public data: Base chain reads (JSON-RPC <code>eth_call</code> and <code>eth_getLogs</code> against public Base endpoints), '
          'public exchange APIs (Coinbase, Binance, Bybit, OKX, Hyperliquid), CoinGecko and the Morpho API. No keys, no paid data. '
          'Each tile on the desk has a source line that links to the endpoint it reads and to the function here that computes it. '
          'The raw output the page draws from is <a href="../data/live.json">data/live.json</a> (refreshed every minute) and <a href="../data/static.json">data/static.json</a> (history and tables). '
          'The page itself does the last arithmetic in the browser: open the page source to read it.</p>'
          + ('<p style="color:var(--ink2)">In this copy, explorer labels of market maker wallets are shown generically.</p>' if PUBLIC else '')
          + f'<p style="color:var(--ink2)">Snapshot taken {time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}.</p>')
(OUT / 'index.html').write_text(page('VVV token desk code', ('',
    f'<div class="box"><div class="bh"><span>{len(FILES)} files</span><span>SHA-256 lets you check a download against this list</span></div><table class="files">{"".join(rows)}</table></div>'
    f'<div class="box"><div class="bh"><span>README</span></div><div class="readme">{readme}</div></div>')))
print('code pages written to', OUT)
