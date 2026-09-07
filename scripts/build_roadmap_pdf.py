#!/usr/bin/env python3
"""The data roadmap as a phone sized PDF.

WHY A PHONE SIZED PAGE. The roadmap is the lead magnet: it is meant to be
forwarded, and the thing it gets forwarded to is a phone. An A4 PDF on a phone
is a page of eight point type you pinch at. So the page is 100 x 178 mm, the
proportions of a phone screen, one column, no sidebars, and the body type is
sized so a line holds about forty characters, which is what a mobile web page
gives you at sixteen pixels. A viewer that fits the page to the screen width
shows it at reading size with nothing to zoom.

WHAT IS ON IT. Every phase, with the three signals that say you are standing
in it, the artefact you hold up when it is done, the exit condition, what
skipping it costs, the four moves with their done when, the usual mistake and
the problems the diagnostic places in that phase. Then the eight ways it fails,
then how to find your own phase. One idea per screen, so a phase opens on a
fresh page and a move never splits across two.

SOURCE OF TRUTH. Every word of phase content comes from the catalogue, the same
file the diagnostic, the report and the six website pages read, so the PDF
cannot drift from the site. Prose that is not in the catalogue (the cover, why
the order matters, the closing) is copied from scripts/build_roadmap_pages.py,
so the PDF says what the site says.

SKIN. The Microsoft house style already used by the site and by the diagnostic
report: Selawik (Microsoft's metric compatible open release of Segoe UI,
installed at ~/.local/share/fonts/selawik), radius 0 everywhere, the four
squares, blue #0078d4 on ink #0e1726.

COPY RULE, hard: no em dashes and no vertical bars in visible text. Separators
are middots. Compound word hyphens that the catalogue itself carries are left
as written.

    .venv/bin/python scripts/build_roadmap_pdf.py [--out FILE] [--html FILE]
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine.catalogue import load  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CATALOGUE = ROOT / "catalogues" / "ai_readiness_v1.yaml"
DEFAULT_OUT = ROOT / "docs" / "the-data-roadmap-mobile.pdf"

# Contact. Same source of record as app/report.py: ~/.claude memory
# reference_travis_contact. Never the personal gmail address.
NAME = "Travis Dayton"
SITE = "realtimedata.ai"
ROADMAP_URL = "https://realtimedata.ai/roadmap"
DIAGNOSTIC_URL = "https://realtimedata.ai/diagnostic"
CONTACT_URL = "https://realtimedata.ai/#contact"
EMAIL = "travis.dayton@realtimedata.ai"
WHATSAPP_DISPLAY = "+34 695 651 093"
WHATSAPP_URL = "https://wa.me/34695651093"
LINKEDIN_DISPLAY = "linkedin.com/in/travisdayton"
LINKEDIN_URL = "https://www.linkedin.com/in/travisdayton"

# Palette, the site's tokens verbatim.
BLUE = "#0078d4"
BLUE_LINK = "#0067b8"
INK = "#0e1726"
TEXT = "#262626"
MUTED = "#616161"
TINT = "#eff6fb"
TINT_LINE = "#cfe0fa"
CHIP_LINE = "#2a446f"
PANEL = "#f5f5f5"
LINE = "#e3e3e3"
RUST = "#a8522c"
RUST_BG = "#fdf6f3"
SQUARES = ("#F25022", "#7FBA00", "#00A4EF", "#FFB900")


def e(v) -> str:
    return html.escape(str(v if v is not None else ""))


CSS = f"""
@page {{
  size: 100mm 178mm;
  margin: 10mm 8mm 12mm 8mm;
  @top-right {{
    content: string(section);
    font-family: Selawik, "Segoe UI", sans-serif; font-size: 7pt; color: {MUTED};
    letter-spacing: .06em; text-transform: uppercase; vertical-align: bottom;
    padding-bottom: 2mm;
  }}
  @bottom-left {{
    content: "{SITE}/roadmap";
    font-family: Selawik, "Segoe UI", sans-serif; font-size: 7pt; color: {MUTED};
    vertical-align: top; padding-top: 2mm;
  }}
  @bottom-right {{
    content: counter(page) " of " counter(pages);
    font-family: Selawik, "Segoe UI", sans-serif; font-size: 7pt; color: {MUTED};
    vertical-align: top; padding-top: 2mm;
  }}
}}
@page :first {{
  margin: 0 8mm 12mm 8mm;
  @top-right {{ content: none; }}
}}

* {{ box-sizing: border-box; border-radius: 0; }}
html {{ hyphens: manual; }}
body {{
  font-family: Selawik, "Segoe UI Variable Text", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  font-size: 11.5pt; line-height: 1.45; font-weight: 400; letter-spacing: -0.02em;
  color: {TEXT}; margin: 0;
}}
h1, h2, h3 {{ color: {INK}; margin: 0; letter-spacing: -0.02em; font-weight: 600; }}
h1 {{ font-size: 26pt; line-height: 1.08; string-set: section content(); }}
h2 {{ font-size: 15pt; line-height: 1.2; margin: 16pt 0 6pt; break-after: avoid; }}
h2 .bar {{ display: block; width: 28pt; height: 2.5pt; background: {BLUE}; margin-bottom: 6pt; }}
h3 {{ font-size: 12.5pt; line-height: 1.25; }}
p {{ margin: 0 0 8pt; }}
a {{ color: {BLUE_LINK}; text-decoration: none; }}
ul {{ margin: 0; padding-left: 14pt; }}
li {{ margin-bottom: 5pt; }}
li:last-child {{ margin-bottom: 0; }}
.lede {{ font-size: 13pt; line-height: 1.35; color: {INK}; }}
.eyebrow {{
  font-size: 8pt; font-weight: 600; letter-spacing: .09em; text-transform: uppercase;
  color: {BLUE_LINK}; margin: 0 0 6pt;
}}
.lab {{
  font-size: 7.5pt; font-weight: 600; letter-spacing: .09em; text-transform: uppercase;
  margin-bottom: 5pt;
}}
section {{ break-before: page; }}
section.cover {{ break-before: auto; }}

/* the four squares, the masthead device */
.rule4 {{ display: flex; height: 4pt; }}
.rule4 i {{ flex: 1; display: block; }}

/* ---------- cover ---------- */
.cover .rule4 {{ margin: 0 -8mm 0; }}
.cover .top {{ padding-top: 24mm; }}
.cover .brand {{ font-weight: 600; color: {INK}; font-size: 11pt; margin-bottom: 30mm; }}
.cover .brand span {{ color: {BLUE}; }}
.cover h1 {{ font-size: 36pt; }}
.cover h1:after {{ content: ""; display: block; height: 3pt; background: {BLUE}; width: 48pt; margin-top: 12pt; }}
.cover .lede {{ margin-top: 14pt; font-size: 14pt; }}
.cover .foot {{ margin-top: 22mm; font-size: 8.5pt; color: {MUTED}; line-height: 1.4; }}
.cover .foot b {{ color: {TEXT}; font-weight: 600; }}

/* ---------- ladder ---------- */
.rung {{
  display: flex; gap: 8pt; padding: 5pt 0; border-top: 1px solid {LINE}; break-inside: avoid;
}}
.rung:last-child {{ border-bottom: 1px solid {LINE}; }}
.rung .num {{ font-size: 22pt; font-weight: 600; color: {BLUE}; line-height: 1; width: 16pt; flex: none; }}
.rung h3 {{ margin-bottom: 2pt; }}
.rung p {{ margin: 0; font-size: 10pt; line-height: 1.3; }}
.rung .art {{ color: {BLUE_LINK}; font-weight: 600; margin-top: 2pt; }}

/* ---------- phase pages ---------- */
.progress {{ display: flex; gap: 3pt; margin: 0 0 12pt; }}
.progress i {{
  flex: 1; display: block; height: 14pt; border: 1px solid {LINE}; color: {MUTED};
  font-style: normal; font-size: 8pt; font-weight: 600; text-align: center; line-height: 13pt;
}}
.progress i.done {{ background: {TINT}; border-color: {TINT_LINE}; color: {CHIP_LINE}; }}
.progress i.on {{ background: {BLUE}; border-color: {BLUE}; color: #fff; }}

.signals {{ background: {TINT}; border: 1px solid {TINT_LINE}; padding: 9pt 11pt; margin: 12pt 0 0; break-inside: avoid; }}
.signals .lab {{ color: {CHIP_LINE}; }}
.signals li {{ margin-bottom: 5pt; }}

.pull {{ border-left: 3pt solid {BLUE}; padding: 2pt 0 2pt 10pt; margin: 14pt 0 0; break-inside: avoid; }}
.pull blockquote {{ margin: 0; font-size: 14pt; line-height: 1.3; color: {INK}; }}
.pull cite {{ display: block; font-style: normal; font-size: 9pt; color: {MUTED}; margin-top: 6pt; }}
.pull cite b {{ color: {TEXT}; font-weight: 600; }}

.outcome {{ border: 1px solid {BLUE}; margin: 4pt 0 8pt; break-inside: avoid; }}
.outcome .hd {{ background: {BLUE}; color: #fff; padding: 5pt 10pt; font-size: 7.5pt; font-weight: 600; letter-spacing: .09em; text-transform: uppercase; }}
.outcome .in {{ padding: 9pt 10pt; }}
.outcome .art {{ font-size: 17pt; font-weight: 600; color: {INK}; line-height: 1.15; margin-bottom: 6pt; }}
.outcome p {{ margin: 0 0 7pt; }}
.outcome .nope {{ font-size: 10pt; color: {MUTED}; border-top: 1px solid {LINE}; padding-top: 7pt; margin: 0; line-height: 1.4; }}
.outcome .nope b {{ color: {RUST}; font-weight: 600; }}
.outcome .principle {{
  font-size: 12.5pt; line-height: 1.3; font-weight: 600; color: {INK}; background: {TINT};
  border-top: 1px solid {TINT_LINE}; margin: 9pt -10pt -9pt; padding: 9pt 10pt;
}}

.done, .warn {{ padding: 8pt 10pt; margin: 0 0 8pt; break-inside: avoid; }}
.done {{ border-left: 3pt solid {BLUE}; background: {PANEL}; }}
.done .lab {{ color: {BLUE_LINK}; }}
.warn {{ border-left: 3pt solid {RUST}; background: {RUST_BG}; }}
.warn .lab {{ color: {RUST}; }}
.done p, .warn p {{ margin: 0; }}

.move {{ border-left: 2pt solid {LINE}; padding: 0 0 12pt 12pt; margin-left: 6pt; position: relative; break-inside: avoid; }}
.move:last-child {{ padding-bottom: 2pt; }}
.move .n {{
  position: absolute; left: -9pt; top: 0; width: 16pt; height: 16pt; background: {BLUE}; color: #fff;
  font-size: 8.5pt; font-weight: 600; text-align: center; line-height: 16pt;
}}
.move h3 {{ margin: 0 0 4pt; padding-top: 1pt; }}
.move p {{ margin: 0 0 5pt; }}
.move .dw {{ font-size: 10pt; color: {MUTED}; line-height: 1.4; }}
.move .dw b {{ color: {TEXT}; font-weight: 600; }}

.causes {{ border: 1px solid {LINE}; padding: 8pt 10pt; margin: 8pt 0 0; }}
.causes li {{ break-inside: avoid; }}
.keep {{ break-inside: avoid; }}
.causes .lab {{ color: {MUTED}; }}
.causes li {{ font-size: 10.5pt; line-height: 1.4; break-inside: avoid; }}

/* ---------- eight ways ---------- */
.fail {{ border-top: 1px solid {LINE}; padding: 8pt 0; break-inside: avoid; }}
.fail:last-child {{ border-bottom: 1px solid {LINE}; }}
.fail .tag {{ font-size: 7.5pt; font-weight: 600; letter-spacing: .09em; text-transform: uppercase; color: {BLUE_LINK}; }}
.fail h3 {{ margin: 2pt 0 4pt; }}
.fail p {{ margin: 0 0 4pt; font-size: 10.5pt; line-height: 1.4; }}
.fail .fm {{ color: {MUTED}; }}
.fail .fm b {{ color: {TEXT}; font-weight: 600; }}

/* ---------- closing ---------- */
.cta {{ background: {INK}; color: #c6d2e2; padding: 12pt 12pt 12pt; margin: 12pt 0 12pt; break-inside: avoid; }}
.cta h3 {{ color: #fff; margin-bottom: 5pt; }}
.cta p {{ font-size: 10.5pt; margin: 0 0 10pt; }}
.btn {{
  display: block; text-align: center; font-size: 12pt; font-weight: 600; background: {BLUE};
  color: #fff; padding: 9pt 10pt;
}}
.cta .url {{ display: block; text-align: center; color: #8fa4c0; font-size: 9pt; margin-top: 6pt; }}
.note {{ font-size: 10pt; color: {MUTED}; line-height: 1.4; border-top: 1px solid {LINE}; padding-top: 8pt; break-inside: avoid; }}
.contact {{ margin-top: 10pt; }}
.contact a {{
  display: block; padding: 7pt 0; border-top: 1px solid {LINE}; font-size: 11pt; color: {TEXT};
  break-inside: avoid;
}}
.contact a:last-child {{ border-bottom: 1px solid {LINE}; }}
.contact a span {{ display: block; color: {MUTED}; font-size: 8pt; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; }}
.contact a b {{ display: block; color: {BLUE_LINK}; font-weight: 600; }}
"""


def squares() -> str:
    return '<div class="rule4">' + "".join(f'<i style="background:{c}"></i>' for c in SQUARES) + "</div>"


def cover(cat, built: dt.date) -> str:
    h = ['<section class="cover">', squares(), '<div class="top">']
    h.append('<div class="brand">Realtime<span>Data</span></div>')
    h.append('<div class="eyebrow">Free · the data roadmap</div>')
    h.append("<h1>The data roadmap</h1>")
    h.append('<p class="lede">The five things you need to start seeing the '
             "benefits of AI in your company.</p>")
    h.append("</div>")
    h.append(f'<div class="foot"><b>Realtime Data Solutions</b> · Barcelona · Alanya<br>'
             f'{ROADMAP_URL.replace("https://", "")} · catalogue v{e(cat.version)} · '
             f'{built.strftime("%B %Y")}</div>')
    h.append("</section>")
    return "".join(h)


def ladder(cat) -> str:
    h = ["<section>"]
    h.append("<h1>The five phases</h1>")
    h.append('<p class="lede" style="margin-top:8pt">In the order they have to happen.</p>')
    h.append('<div style="margin-top:10pt">')
    for p in cat.phases:
        h.append('<div class="rung">')
        h.append(f'<span class="num">{p.index}</span>')
        h.append(f"<div><h3>{e(p.short)}</h3><p>{e(p.becomes_possible.split('.')[0])}.</p>")
        if p.outcome.get("artefact"):
            h.append(f'<p class="art">You end up with: {e(p.outcome["artefact"])}</p>')
        h.append("</div></div>")
    h.append("</div>")
    h.append("</section>")

    h.append("<section>")
    h.append("<h1>Why the order matters</h1>")
    # Verbatim from the site index page (build_roadmap_pages.index_page).
    h.append('<p class="lede" style="margin-top:8pt">Each phase is the ground the next one stands on.</p>')
    h.append("<p>You cannot agree what a customer is across systems you cannot search. "
             "You cannot instrument a process nobody owns. You cannot pass a security "
             "review on a system whose data flows nobody has written down. Doing them "
             "out of order feels like progress and produces none.</p>")
    h.append("<p>This is also why a small problem in an early phase outranks a large one "
             "later. A phase 0 gap at twelve percent likelihood beats a phase 4 gap at "
             "seventy, because the phase 4 work will not survive without it.</p>")
    h.append('<div class="done"><div class="lab">The rule</div><p>Your position on the '
             "ladder is the earliest phase that is still live, not the phase of your "
             "most likely problem.</p></div>")
    h.append("</section>")
    return "".join(h)


def progress(cat, current: int) -> str:
    cells = []
    for p in cat.phases:
        cls = "done" if p.index < current else ("on" if p.index == current else "")
        cells.append(f'<i class="{cls}">{p.index}</i>')
    return '<div class="progress">' + "".join(cells) + "</div>"


def phase(cat, p) -> str:
    causes = [c for c in cat.hypotheses if c.phase == p.index]
    h = ['<section class="phase">']
    h.append(progress(cat, p.index))
    h.append(f'<div class="eyebrow">Phase {p.index} · step {p.index + 1} of {len(cat.phases)}</div>')
    h.append(f"<h1>{e(p.short)}</h1>")
    h.append(f'<p class="lede" style="margin-top:8pt">{e(p.becomes_possible)}</p>')

    if p.you_are_here_if:
        h.append('<div class="signals"><div class="lab">You are in this phase if</div><ul>')
        for s in p.you_are_here_if:
            h.append(f"<li>{e(s)}</li>")
        h.append("</ul></div>")

    if p.quote.get("text"):
        src = "<b>" + e(p.quote["source"]) + "</b>" + (
            ", " + e(p.quote["publisher"]) if p.quote.get("publisher") else "")
        if p.quote.get("url"):
            src = f'<a href="{e(p.quote["url"])}">{src}</a>'
        h.append('<div class="pull"><blockquote>&ldquo;' + e(p.quote["text"]) +
                 "&rdquo;</blockquote><cite>" + src + "</cite></div>")

    h.append('<h2><span class="bar"></span>What you end up with</h2>')
    if p.outcome.get("artefact"):
        h.append('<div class="outcome"><div class="hd">The artefact</div><div class="in">')
        h.append(f'<div class="art">{e(p.outcome["artefact"])}</div>')
        h.append(f"<p>{e(p.outcome['what'])}</p>")
        if p.outcome.get("not_this"):
            h.append(f'<p class="nope"><b>Not this.</b> {e(p.outcome["not_this"])}</p>')
        if p.outcome.get("principle"):
            h.append(f'<p class="principle">{e(p.outcome["principle"])}</p>')
        h.append("</div></div>")
    h.append(f'<div class="done"><div class="lab">You are done when</div><p>{e(p.exit_condition)}</p></div>')
    h.append(f'<div class="warn"><div class="lab">What skipping it costs</div><p>{e(p.skipping_costs)}</p></div>')

    if p.moves:
        h.append('<div class="keep"><h2><span class="bar"></span>What you actually do</h2>')
        h.append("<p>Four moves. None of them needs a platform, and none of them is "
                 "glamorous. That is the point: this is the work that gets skipped, "
                 "which is why so many companies are stuck a phase earlier than they think.</p>")
        for i, m in enumerate(p.moves, 1):
            h.append(f'<div class="move"><span class="n">{i}</span>')
            h.append(f"<h3>{e(m['name'])}</h3><p>{e(m['what'])}</p>")
            h.append(f'<div class="dw"><b>Done when:</b> {e(m["done_when"])}</div></div>')
            if i == 1:
                h.append("</div>")

    if p.mistake:
        h.append('<h2><span class="bar"></span>The usual mistake</h2>')
        h.append(f"<p>{e(p.mistake)}</p>")

    if causes:
        h.append('<div class="causes"><div class="lab">Problems that live in this phase</div><ul>')
        for c in causes:
            h.append(f"<li><b>{e(c.name)}.</b> {e(c.summary)}</li>")
        h.append("</ul></div>")
    h.append("</section>")
    return "".join(h)


def eight_ways(cat) -> str:
    h = ["<section>"]
    n = len(cat.hypotheses)
    words = {8: "Eight", 6: "Six", 7: "Seven", 9: "Nine", 10: "Ten"}.get(n, str(n))
    h.append(f"<h1>{words} ways it fails</h1>")
    h.append('<p class="lede" style="margin-top:8pt">The problems the diagnostic tells '
             "apart, in phase order, each with its first move.</p>")
    h.append('<div style="margin-top:8pt">')
    for c in sorted(cat.hypotheses, key=lambda c: c.phase):
        ph = cat.phases[c.phase]
        h.append('<div class="fail">')
        h.append(f'<div class="tag">{e(ph.name)}</div>')
        h.append(f"<h3>{e(c.name)}</h3>")
        h.append(f"<p>{e(c.summary)}</p>")
        if c.first_move:
            h.append(f'<p class="fm"><b>First move:</b> {e(c.first_move)}</p>')
        h.append("</div>")
    h.append("</div></section>")
    return "".join(h)


def closing() -> str:
    h = ["<section>"]
    h.append("<h1>Which phase are you in?</h1>")
    # Verbatim from the site index page and the phase page aside.
    h.append('<p class="lede" style="margin-top:8pt">The one thing this roadmap will not tell you.</p>')
    h.append("<p>Reading five descriptions and picking the one that feels right is how "
             "companies end up two phases ahead of themselves. The diagnostic asks the "
             "questions that separate the phases. Fourteen questions at most, about six "
             "minutes, no sign up.</p>")
    h.append('<div class="cta"><h3>Find your phase, free</h3>'
             "<p>It names the most likely cause, the problem travelling with it, where you "
             "sit on the roadmap, and what the symptoms are costing you each year. You "
             "leave with a report you can forward.</p>"
             f'<a class="btn" href="{DIAGNOSTIC_URL}">Get my roadmap position</a>'
             f'<a class="url" href="{DIAGNOSTIC_URL}">{DIAGNOSTIC_URL.replace("https://", "")}</a></div>')
    h.append('<p class="note">These phases and the order between them are not a survey. '
             "They are written down from delivered work, and every completed diagnostic "
             "updates them. Treat this as a well informed hypothesis, not a finding.</p>")
    h.append('<div class="contact">')
    h.append(f'<a href="{ROADMAP_URL}"><span>The roadmap online</span><b>{SITE}/roadmap</b></a>')
    h.append(f'<a href="{CONTACT_URL}"><span>Talk about execution</span><b>{SITE}</b></a>')
    h.append(f'<a href="mailto:{EMAIL}"><span>Email</span><b>{EMAIL}</b></a>')
    h.append(f'<a href="{WHATSAPP_URL}"><span>WhatsApp</span><b>{WHATSAPP_DISPLAY}</b></a>')
    h.append(f'<a href="{LINKEDIN_URL}"><span>LinkedIn</span><b>{LINKEDIN_DISPLAY}</b></a>')
    h.append("</div>")
    h.append("</section>")
    return "".join(h)


def document(cat, built: dt.date) -> str:
    body = cover(cat, built) + ladder(cat) + "".join(phase(cat, p) for p in cat.phases) \
        + eight_ways(cat) + closing()
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>The data roadmap · Realtime Data</title>
<meta name="author" content="{e(NAME)}, Realtime Data Solutions">
<meta name="description" content="Five phases in the order they have to happen before AI pays off. The ladder is the same for everyone; where you are on it is not.">
<meta name="generator" content="build_roadmap_pdf.py from {e(CATALOGUE.name)} v{e(cat.version)}">
<style>{CSS}</style>
</head>
<body>{body}</body>
</html>
"""


def check_copy(text: str) -> None:
    """The copy rule, enforced rather than remembered. Vertical bars and em or
    en dashes are never allowed in the visible text; a compound word hyphen the
    catalogue carries is."""
    import re
    visible = re.sub(r"<style.*?</style>", "", text, flags=re.S)
    visible = re.sub(r"<[^>]+>", " ", visible)
    visible = html.unescape(visible)
    bad = sorted({ch for ch in visible if ch in "—–|"})
    if bad:
        sys.exit(f"copy rule: forbidden characters in visible text: {bad}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="PDF path to write")
    ap.add_argument("--html", default="", help="also write the intermediate HTML here")
    args = ap.parse_args()

    cat = load(CATALOGUE)
    if not cat.phases:
        sys.exit("catalogue defines no phases")

    doc = document(cat, dt.date.today())
    check_copy(doc)
    if args.html:
        Path(args.html).write_text(doc, encoding="utf-8")

    from weasyprint import HTML  # imported late so --help works without the venv
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=doc, base_url=str(ROOT)).write_pdf(str(out))
    print(f"  {out}  {out.stat().st_size // 1024} KB  from {CATALOGUE.name} v{cat.version}")


if __name__ == "__main__":
    main()
