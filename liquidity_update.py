"""Publish the December 22 study above the historical unlock playbook."""
from hashlib import sha256
from html import escape
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SOURCE = Path(__file__).resolve().parent / "research" / "liquidity-20261222"
FILES = {
    "38-recipients.csv": "38 addresses",
    "route-lots.csv": "741 attributed lots",
    "breakdown.csv": "Routing windows",
    "markets.csv": "Venue depth",
    "scenarios.csv": "Order simulations",
    "plan.md": "Full report",
    "replay.zip": "Data and offline replay",
}


def _publish(out):
    data = out / "data"
    data.mkdir(parents=True, exist_ok=True)
    with ZipFile(data / "liquidity-replay.zip", "w") as archive:
        manifest = (SOURCE / "SHA256SUMS").read_text()
        for row in manifest.splitlines() + [sha256(manifest.encode()).hexdigest() + "  SHA256SUMS"]:
            digest, name = row.split("  ")
            if Path(name).name != name:
                raise ValueError(name)
            content = (SOURCE / name).read_bytes()
            if sha256(content).hexdigest() != digest:
                raise ValueError(f"Liquidity archive checksum mismatch for {name}")
            archive.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)
            public = "plan.md" if name == "VVV-liquidity-plan.md" else name
            if public in FILES:
                (data / ("liquidity-" + public)).write_bytes(content)


def _inline(text):
    text = escape(text).replace("https://vvv-token-desk.vercel.app/", "/")
    text = re.sub(r'\[([^\]]+)\]\(((?:/|https://)[^)]+)\)', r'<a href="\2">\1</a>', text)
    return re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)


def _table(block, title):
    rows = [[c.strip() for c in line.strip("|").split("|")] for line in block.splitlines()]
    headers = rows[0]
    cells = "".join(f'<th scope="col">{_inline(c)}</th>' for c in headers)
    body = []
    for row in rows[2:]:
        if len(row) != len(headers):
            raise ValueError(title)
        values = "".join(f'<td data-label="{escape(label)}">{_inline(value)}</td>'
                         for label, value in zip(headers[1:], row[1:]))
        body.append(f'<tr><th scope="row">{_inline(row[0])}</th>{values}</tr>')
    return (f'<div class="tw"><table aria-label="{escape(title)}"><thead><tr>{cells}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


STYLE = """
<style>
#venue-depth,#venue-depth [id],#earlier-plan{scroll-margin-top:135px}
#venue-depth .hero,#venue-depth .step{padding:clamp(15px,3vw,26px)}
#venue-depth p{max-width:84ch;overflow-wrap:anywhere}
#venue-depth h2,#earlier-plan h2{margin:0;line-height:1.28;font-size:21px}
#venue-depth .toc a{display:flex;align-items:center;min-height:40px}
#venue-depth td,#venue-depth th:not(:first-child){text-align:right;font-variant-numeric:tabular-nums}
#venue-depth tbody th{text-transform:none;font-size:14px;letter-spacing:normal;color:var(--ink);background:none}
#venue-depth tbody tr:last-child>*{border-bottom:0}
#venue-depth p:last-child{margin-bottom:0}
#venue-depth .lg-box p{font-size:14px}
@media(max-width:720px){
 #venue-depth table,#venue-depth tbody,#venue-depth tr,#venue-depth tbody th{display:block}
 #venue-depth thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
 #venue-depth tr{border-top:1px solid var(--border);padding:10px 0}
 #venue-depth tbody th{padding:3px 0;font-weight:700;border:0}
 #venue-depth td{display:grid;grid-template-columns:1fr minmax(0,40%);gap:10px;padding:4px 0;border:0}
 #venue-depth td:before{content:attr(data-label);text-align:left;color:var(--ink2);font-size:13px}
 #venue-depth .toc a{min-height:44px}
}
</style>
"""


def liquidity_page(original_html: str, out: Path) -> str:
    """Render the checked-in study and keep all legacy playbook anchors intact."""
    _publish(out)
    blocks = (SOURCE / "VVV-liquidity-plan.md").read_text().strip().split("\n\n")
    title = blocks[0].removeprefix("# ")
    anchors = iter(("wallet-routes", "order-impact", "quoting-plan"))
    parts = ['<article id="venue-depth"><div class="hero">',
             f'<div class="eyebrow">{_inline(blocks[1].strip("*"))}</div><h1>{escape(title)}</h1>']
    in_hero = True
    for block in blocks[2:]:
        if block.startswith("## "):
            if in_hero:
                parts.append('<nav class="toc" aria-label="Liquidity study"><a href="#wallet-routes">Wallet routes</a>'
                             '<a href="#order-impact">Order impact</a><a href="#quoting-plan">Quoting plan</a>'
                             '<a href="/refill-study.html">Test refill assumptions</a><a href="#venue-files">Data and replay</a><a href="#earlier-plan">Earlier model</a></nav></div>')
                in_hero = False
            else:
                parts.append('</section>')
            title = block[3:]
            parts.append(f'<section class="step" id="{next(anchors)}"><h2>{_inline(title)}</h2>')
        elif block.startswith("|"):
            label = block.split("|", 2)[1].strip() if in_hero else title
            parts.append(_table(block, label))
        elif block.startswith("1. "):
            parts.append('<div class="logic-grid">')
            for line in block.splitlines():
                heading, text = line.split("**")[1:]
                parts.append(f'<div class="lg-box do"><h4>{escape(heading)}</h4><p>{_inline(text)}</p></div>')
            parts.append('</div>')
        else:
            parts.append(f'<p>{_inline(block)}</p>')
    parts.append('</section><section class="step" id="venue-files"><h2>Data and replay</h2>'
                 '<p>The ZIP includes the captured books, pool calls, normalized receipt evidence and Python scripts. '
                 'Both the wallet analysis and order simulations run offline. Start with README.md.</p>'
                 '<nav class="toc" aria-label="Download liquidity data">')
    parts.extend(f'<a download href="/data/liquidity-{name}">{label}</a>' for name, label in FILES.items())
    parts.append('</nav></section></article>')
    before, marker, after = original_html.partition('<div class="hero">')
    if not marker or '<h1>' not in after:
        raise ValueError("Missing playbook hero")
    earlier = ('<div class="hero" id="earlier-plan"><div class="eyebrow">Earlier model · 18 December 2026 market data</div>'
               '<p>The original scenarios below assume full warrant exercise and use the earlier liquidity snapshot. '
               'The −4.6% preset assumes $3.5m of bids inside 2%, $3m in monthly offsets and no liquidation shocks. With $2m of bids and those same other settings, the modeled decline was 9.9%. <a href="/refill-study.html#planner">Compare all six scenarios</a> or see the <a href="#venue-depth">Dec 22 venue targets</a>.</p>')
    after = after.replace('<h1>', '<h2>', 1).replace('</h1>', '</h2>', 1)
    return before.replace('</head>', STYLE + '</head>', 1) + "\n".join(parts) + earlier + after
