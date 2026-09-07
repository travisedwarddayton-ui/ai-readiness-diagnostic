#!/usr/bin/env python3
"""Generate the published roadmap pages for realtimedata.ai.

FORM. Taken from acquisition.com/training, read live in a headless Chromium on
2026-09-01 rather than from memory. What was copied is the STRUCTURE, which is
what makes that page work as a funnel:

  - one page per stage, not one long page, so each is a separate thing to land on
  - a persistent left rail listing every stage with the current one highlighted,
    so a reader sees the whole ladder on every page and knows where they are
  - each stage carries an explicit self identification cue. Hormozi uses employee
    bands, "(0-1)", "(5-9)". We cannot use headcount because our phases are not
    about size, so the equivalent is three observable symptoms per phase.
  - one loud call to action to the personalised version, repeated on every page,
    because the generic ladder is the lead magnet and the personal position is
    the thing only we can give them
  - a resources block

What was NOT copied is the skin. Their purple and black is their brand. These
pages use the Microsoft house style already grounded for the rest of this estate.

SOURCE OF TRUTH. Every word of phase content comes from the catalogue, the same
file the diagnostic and the PDF read, so the site cannot drift from the engine.
Adding a phase or rewording a move means editing the YAML and re running this.

    .venv/bin/python scripts/build_roadmap_pages.py [--out DIR]
"""

from __future__ import annotations

import argparse
import html
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine.catalogue import load  # noqa: E402

DEFAULT_OUT = "/mnt/projects/dev/realtimedata-site/public/roadmap"
CATALOGUE = Path(__file__).resolve().parent.parent / "catalogues" / "ai_readiness_v1.yaml"


def e(v) -> str:
    return html.escape(str(v if v is not None else ""))


CSS = """
:root{
  --blue:#0078d4; --blue-hover:#106ebe; --blue-press:#005a9e; --blue-link:#0067b8;
  --ink:#0e1726; --text:#262626; --muted:#616161; --navy:#17253d;
  --chip-bg:#e6effd; --chip-line:#2a446f;
  --surface:#fff; --panel:#f5f5f5; --gray:#f2f2f2; --tint:#eff6fb;
  --line:#e3e3e3; --line-strong:#8a8886;
  --display:"Segoe UI Variable Display","Segoe UI",SegoeUI,Selawik,"Open Sans","Helvetica Neue",Helvetica,Arial,sans-serif;
  --sans:"Segoe UI Variable Text","Segoe UI",SegoeUI,Selawik,"Open Sans","Helvetica Neue",Helvetica,Arial,sans-serif;
}
*{box-sizing:border-box;border-radius:0}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--surface);color:var(--text);
  font-family:var(--sans);font-size:16px;line-height:1.5;letter-spacing:-.03em}
h1,h2,h3,h4{font-family:var(--display);color:var(--ink);letter-spacing:-.02em;margin:0}
a{color:var(--blue-link)}
.wrap{max-width:1180px;margin:0 auto;padding:0 24px}

.topbar{border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--surface);z-index:20}
.topbar .wrap{display:flex;align-items:center;gap:16px;height:56px}
.brand{font-family:var(--display);font-weight:600;color:var(--ink);text-decoration:none;font-size:15px}
.brand span{color:var(--blue)}
.topbar nav{margin-left:auto;font-size:14px;display:flex;gap:18px}
.topbar nav a{color:var(--muted);text-decoration:none}
.topbar nav a:hover{color:var(--blue-link)}

.rule4{display:flex;height:5px}
.rule4 i{flex:1}

.masthead{text-align:center;padding:44px 0 30px}
.masthead .eyebrow{font-size:12px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--blue-link);margin-bottom:12px}
.masthead h1{font-size:42px;line-height:1.1;font-weight:600;display:inline-block}
.masthead h1:after{content:"";display:block;height:3px;background:var(--blue);margin:14px auto 0;width:64px}
.masthead p{max-width:62ch;margin:16px auto 0;color:var(--text);font-size:17px}

.cols{display:grid;grid-template-columns:250px minmax(0,1fr) 280px;gap:32px;align-items:start;padding-bottom:56px}

/* left rail, the whole ladder visible on every page */
.rail{background:var(--ink);padding:8px 0;position:sticky;top:72px}
.rail a{display:block;padding:12px 18px;color:#c6d2e2;text-decoration:none;font-size:14.5px;border-left:3px solid transparent}
.rail a:hover{background:#1b2942;color:#fff}
.rail a.on{background:var(--blue);color:#fff;font-weight:600;border-left-color:#fff}
.rail a small{display:block;color:#8fa4c0;font-size:12px;font-weight:400;margin-top:2px}
.rail a.on small{color:#d6e6f7}
.rail .sep{height:1px;background:#2a3b58;margin:8px 18px}

.body h2{font-size:23px;font-weight:600;margin:34px 0 6px}
.body h2:first-child{margin-top:0}
.body h2 .bar{display:block;width:36px;height:3px;background:var(--blue);margin-bottom:10px}
.body p{margin:0 0 12px;max-width:66ch}
.lede{font-size:19px;line-height:1.4;color:var(--ink)}

.signals{background:var(--tint);border:1px solid #cfe0fa;padding:18px 22px;margin:6px 0 4px}
.signals .lab{font-size:12px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--chip-line);margin-bottom:10px}
.signals ul{margin:0;padding-left:20px}
.signals li{margin-bottom:7px}
.signals li:last-child{margin-bottom:0}

.move{border-left:3px solid var(--line);padding:0 0 20px 20px;position:relative}
.move:last-child{padding-bottom:4px}
.move .n{position:absolute;left:-13px;top:0;width:23px;height:23px;background:var(--blue);color:#fff;
  font-size:12px;font-weight:600;display:flex;align-items:center;justify-content:center}
.move h3{font-size:17px;font-weight:600;margin:0 0 6px}
.move p{margin:0 0 8px}
.move .dw{font-size:14px;color:var(--muted)}
.move .dw b{color:var(--text)}

.warn{border-left:3px solid #a8522c;background:#fdf6f3;padding:16px 20px;margin:6px 0}
.warn .lab{font-size:12px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:#a8522c;margin-bottom:6px}
.warn p{margin:0}
.done{border-left:3px solid var(--blue);background:var(--panel);padding:16px 20px;margin:6px 0}
.done .lab{font-size:12px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--blue-link);margin-bottom:6px}
.done p{margin:0}

.causes{border:1px solid var(--line);padding:16px 20px;margin:10px 0}
.causes .lab{font-size:12px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.causes li{margin-bottom:5px}
.causes ul{margin:0;padding-left:20px}

/* right rail */
.aside{position:sticky;top:72px}
.cta{background:var(--ink);color:#c6d2e2;padding:22px}
.cta h3{color:#fff;font-size:18px;margin-bottom:8px}
.cta p{font-size:14px;margin:0 0 16px}
.btn{display:block;text-align:center;font-family:var(--sans);font-size:15px;font-weight:600;
  background:var(--blue);color:#fff;border:1px solid var(--blue);padding:12px 18px;text-decoration:none}
.btn:hover{background:var(--blue-hover);border-color:var(--blue-hover);color:#fff}
.res{border:1px solid var(--line);padding:16px 18px;margin-top:16px}
.res .lab{font-size:12px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);margin-bottom:10px}
.res a{display:block;font-size:14.5px;margin-bottom:8px;text-decoration:none}
.res a:hover{text-decoration:underline}

.pager{display:flex;gap:12px;margin-top:34px;border-top:1px solid var(--line);padding-top:20px}
.pager a{flex:1;text-decoration:none;border:1px solid var(--line);padding:14px 16px}
.pager a:hover{border-color:var(--blue)}
.pager small{display:block;font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;font-weight:600}
.pager b{display:block;color:var(--ink);font-size:16px;font-weight:600;margin-top:3px}
.pager .next{text-align:right}

/* index page */
.ladder{display:grid;gap:14px;margin:8px 0 0}
.rung{border:1px solid var(--line);padding:20px 24px;display:grid;grid-template-columns:52px minmax(0,1fr) auto;gap:20px;align-items:start;text-decoration:none}
.rung:hover{border-color:var(--blue);background:var(--tint)}
.rung .num{font-family:var(--display);font-size:30px;font-weight:600;color:var(--blue);line-height:1}
.rung h3{font-size:19px;font-weight:600;margin-bottom:5px}
.rung p{margin:0;color:var(--text);font-size:15px;max-width:70ch}
.rung .go{color:var(--blue-link);font-size:14px;font-weight:600;white-space:nowrap;align-self:center}

.outcome{border:1px solid var(--blue);margin:18px 0 6px}
.outcome .hd{background:var(--blue);color:#fff;padding:9px 20px;font-size:12px;
  font-weight:600;letter-spacing:.09em;text-transform:uppercase}
.outcome .in{padding:18px 22px}
.outcome .art{font-family:var(--display);font-size:24px;font-weight:600;color:var(--ink);
  letter-spacing:-.02em;margin-bottom:8px}
.outcome p{margin:0 0 10px;max-width:64ch}
.outcome .nope{font-size:14px;color:var(--muted);border-top:1px solid var(--line);padding-top:11px;margin:0}
.outcome .nope b{color:#a8522c;font-weight:600}
.outcome .principle{font-family:var(--display);font-size:19px;line-height:1.35;
  font-weight:600;color:var(--ink);letter-spacing:-.02em;background:var(--tint);
  border-top:1px solid #cfe0fa;margin:16px -22px -18px;padding:16px 22px}
@media(max-width:1000px){.outcome .principle{font-size:17px}}

.pull{border-left:4px solid var(--blue);padding:4px 0 4px 22px;margin:22px 0 24px}
.pull blockquote{margin:0;font-family:var(--display);font-size:23px;line-height:1.32;
  color:var(--ink);font-weight:400;letter-spacing:-.02em;max-width:26ch}
.pull cite{display:block;font-style:normal;font-size:13.5px;color:var(--muted);margin-top:11px}
.pull cite b{color:var(--text);font-weight:600}
.pull cite a{text-decoration:none}
.pull cite a:hover{text-decoration:underline}
@media(max-width:1000px){.pull blockquote{font-size:19px;max-width:none}}

footer{border-top:1px solid var(--line);padding:26px 0 46px;font-size:13px;color:var(--muted)}
footer a{color:var(--muted)}

@media(max-width:1000px){
  .cols{grid-template-columns:1fr;gap:26px}
  .rail,.aside{position:static}
  .rail{display:flex;flex-wrap:wrap;padding:6px}
  .rail a{border-left:0;border-bottom:3px solid transparent;padding:9px 13px}
  .rail a small{display:none}
  .rail .sep{display:none}
  .masthead h1{font-size:31px}
  .rung{grid-template-columns:40px minmax(0,1fr);gap:14px}
  .rung .go{display:none}
}
"""

SQUARES = ("#F25022", "#7FBA00", "#00A4EF", "#FFB900")


def chrome(title: str, description: str, canonical: str, body: str) -> str:
    squares = "".join(f'<i style="background:{c}"></i>' for c in SQUARES)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:image" content="https://realtimedata.ai/img/og-realtimedata.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Realtime Data: AI agents and automation for your business. Barcelona and Alanya.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="https://realtimedata.ai/img/og-realtimedata.png">
<style>{CSS}</style>
</head>
<body>
<header class="topbar"><div class="wrap">
  <a class="brand" href="/">Realtime<span>Data</span></a>
  <nav><a href="/roadmap">The roadmap</a><a href="/diagnostic">Free diagnostic</a><a href="/work">The work</a></nav>
</div></header>
<div class="rule4">{squares}</div>
{body}
<footer><div class="wrap">
  Realtime Data Solutions · <a href="/locations#barcelona">Barcelona</a> · <a href="/locations#alanya">Alanya</a> ·
  <a href="/roadmap">The roadmap</a> ·
  <a href="/diagnostic">Free diagnostic</a> ·
  <a href="/#contact">Contact</a>
</div></footer>
</body></html>
"""


def rail(phases, current_slug: str) -> str:
    h = ['<nav class="rail">']
    on = "" if current_slug else " class=\"on\""
    h.append(f'<a href="/roadmap"{on}>Start here<small>The whole ladder</small></a>')
    h.append('<div class="sep"></div>')
    for p in phases:
        cls = ' class="on"' if p.slug == current_slug else ""
        h.append(f'<a href="/roadmap/{e(p.slug)}"{cls}>{e(p.name)}'
                 f"<small>{e(p.becomes_possible.split('.')[0])}.</small></a>")
    h.append('<div class="sep"></div>')
    h.append('<a href="/diagnostic">Find your phase<small>Free, six minutes</small></a>')
    return "".join(h) + "</nav>"


def aside(phase=None) -> str:
    h = ['<div class="aside"><div class="cta">']
    h.append("<h3>Which phase are you in?</h3>")
    if phase is None:
        h.append("<p>The ladder is the same for everyone. Where you are on it is not. "
                 "Fourteen questions at most, about six minutes, no sign up.</p>")
    else:
        h.append("<p>Reading a phase and recognising yourself is not the same as being "
                 "sure. The diagnostic asks the questions that tell the phases apart.</p>")
    h.append('<a class="btn" href="/diagnostic">Get my roadmap position</a>')
    h.append("</div>")
    h.append('<div class="res"><div class="lab">Relevant resources</div>')
    h.append('<a href="/diagnostic">The readiness diagnostic</a>')
    h.append('<a href="/roadmap">All five phases</a>')
    h.append('<a href="/#contact">Talk to us about execution</a>')
    h.append("</div></div>")
    return "".join(h)


def phase_page(cat, p) -> str:
    causes = [h for h in cat.hypotheses if h.phase == p.index]
    prev_p = cat.phases[p.index - 1] if p.index > 0 else None
    next_p = cat.phases[p.index + 1] if p.index + 1 < len(cat.phases) else None

    b = ['<div class="wrap">']
    b.append('<div class="masthead">')
    # "Phase 1 of 4" would be wrong on a five rung ladder that starts at zero,
    # so the counter is an ordinal step and the phase keeps its own number.
    b.append(f'<div class="eyebrow">The data roadmap · step {p.index + 1} of {len(cat.phases)}</div>')
    b.append(f"<h1>{e(p.short)}</h1>")
    b.append(f"<p>{e(p.becomes_possible)}</p>")
    b.append("</div>")

    b.append('<div class="cols">')
    b.append(rail(cat.phases, p.slug))

    b.append('<main class="body">')
    if p.you_are_here_if:
        b.append('<div class="signals"><div class="lab">You are in this phase if</div><ul>')
        for s in p.you_are_here_if:
            b.append(f"<li>{e(s)}</li>")
        b.append("</ul></div>")

    if p.quote.get("text"):
        # Quoted briefly and attributed in full. The book is not linked: the
        # copy that was read to verify this carries its own infringement notice,
        # and a page selling governance credibility does not point at that.
        src = "<b>" + e(p.quote["source"]) + "</b>" + (
            ", " + e(p.quote["publisher"]) if p.quote.get("publisher") else "")
        if p.quote.get("url"):
            src = f'<a href="{e(p.quote["url"])}" rel="noopener">{src}</a>'
        b.append('<div class="pull"><blockquote>&ldquo;' + e(p.quote["text"]) +
                 "&rdquo;</blockquote><cite>" + src + "</cite></div>")

    b.append('<h2><span class="bar"></span>What this phase buys you</h2>')
    b.append(f'<p class="lede">{e(p.becomes_possible)}</p>')
    if p.outcome.get("artefact"):
        b.append('<div class="outcome"><div class="hd">What you end up with</div><div class="in">')
        b.append(f'<div class="art">{e(p.outcome["artefact"])}</div>')
        b.append(f"<p>{e(p.outcome['what'])}</p>")
        if p.outcome.get("not_this"):
            b.append(f'<p class="nope"><b>Not this.</b> {e(p.outcome["not_this"])}</p>')
        if p.outcome.get("principle"):
            b.append(f'<p class="principle">{e(p.outcome["principle"])}</p>')
        b.append("</div></div>")

    b.append(f'<div class="done"><div class="lab">You are done when</div><p>{e(p.exit_condition)}</p></div>')
    b.append(f'<div class="warn"><div class="lab">What skipping it costs</div><p>{e(p.skipping_costs)}</p></div>')

    if p.moves:
        b.append('<h2><span class="bar"></span>What you actually do</h2>')
        b.append("<p>Four moves. None of them needs a platform, and none of them is "
                 "glamorous. That is the point: this is the work that gets skipped, "
                 "which is why so many companies are stuck a phase earlier than they think.</p>")
        for i, m in enumerate(p.moves, 1):
            b.append(f'<div class="move"><span class="n">{i}</span>')
            b.append(f"<h3>{e(m['name'])}</h3><p>{e(m['what'])}</p>")
            b.append(f'<div class="dw"><b>Done when:</b> {e(m["done_when"])}</div></div>')

    if p.mistake:
        b.append('<h2><span class="bar"></span>The usual mistake</h2>')
        b.append(f"<p>{e(p.mistake)}</p>")

    if causes:
        b.append('<div class="causes"><div class="lab">Problems that live in this phase</div><ul>')
        for c in causes:
            b.append(f"<li><b>{e(c.name)}.</b> {e(c.summary)}</li>")
        b.append("</ul></div>")

    b.append('<div class="pager">')
    if prev_p:
        b.append(f'<a href="/roadmap/{e(prev_p.slug)}"><small>Previous</small>'
                 f"<b>{e(prev_p.name)}</b></a>")
    if next_p:
        b.append(f'<a class="next" href="/roadmap/{e(next_p.slug)}"><small>Next</small>'
                 f"<b>{e(next_p.name)}</b></a>")
    else:
        b.append('<a class="next" href="/diagnostic"><small>Last phase</small>'
                 "<b>Find out where you actually are</b></a>")
    b.append("</div></main>")

    b.append(aside(p))
    b.append("</div></div>")

    return chrome(
        f"{p.short} · The data roadmap · Realtime Data",
        p.becomes_possible[:180],
        f"https://realtimedata.ai/roadmap/{p.slug}",
        "".join(b),
    )


def index_page(cat) -> str:
    b = ['<div class="wrap">']
    b.append('<div class="masthead">')
    b.append('<div class="eyebrow">Free</div>')
    b.append("<h1>The data roadmap</h1>")
    b.append("<p>The five things you need to start seeing the benefits of AI in your "
             "company.</p>")
    b.append("</div>")

    b.append('<div class="cols">')
    b.append(rail(cat.phases, ""))
    b.append('<main class="body">')
    b.append('<h2><span class="bar"></span>The five phases</h2>')
    b.append('<div class="ladder">')
    for p in cat.phases:
        b.append(f'<a class="rung" href="/roadmap/{e(p.slug)}">')
        b.append(f'<span class="num">{p.index}</span>')
        art = (f'<p style="color:var(--blue-link);font-weight:600;margin-top:6px">'
               f'You end up with: {e(p.outcome["artefact"])}</p>') if p.outcome.get("artefact") else ""
        b.append(f"<span><h3>{e(p.short)}</h3><p>{e(p.becomes_possible)}</p>{art}</span>")
        b.append('<span class="go">Read it</span></a>')
    b.append("</div>")

    b.append('<h2><span class="bar"></span>Why the order matters</h2>')
    b.append("<p>You cannot agree what a customer is across systems you cannot search. "
             "You cannot instrument a process nobody owns. You cannot pass a security "
             "review on a system whose data flows nobody has written down. Each phase is "
             "the ground the next one stands on, which is why doing them out of order "
             "feels like progress and produces none.</p>")
    b.append("<p>This is also why a small problem in an early phase outranks a large one "
             "later. A phase 0 gap at twelve percent likelihood beats a phase 4 gap at "
             "seventy, because the phase 4 work will not survive without it.</p>")

    b.append('<h2><span class="bar"></span>What this roadmap will not tell you</h2>')
    b.append("<p>Which phase you are in. That is the one part that is specific to you, "
             "and reading five descriptions and picking the one that feels right is how "
             "companies end up two phases ahead of themselves. The diagnostic asks the "
             "questions that separate the phases, and it takes about six minutes.</p>")
    b.append('<div class="pager"><a class="next" href="/diagnostic">'
             "<small>Next</small><b>Find your phase, free</b></a></div>")
    b.append("</main>")
    b.append(aside(None))
    b.append("</div></div>")

    # The title is the one the SEO pass of 2026-09-05 put on the deployed page
    # by hand; carried here so a regeneration cannot revert it.
    return chrome(
        "Data roadmap: five phases before AI pays off · Realtime Data",
        "Five phases in the order they have to happen, free. The ladder is the same for "
        "everyone; where you are on it is not.",
        "https://realtimedata.ai/roadmap",
        "".join(b),
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()

    cat = load(CATALOGUE)
    if not cat.phases:
        sys.exit("catalogue defines no phases")
    for p in cat.phases:
        if not p.slug:
            sys.exit(f"phase {p.index} has no slug, cannot build a URL for it")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    written = []
    idx = out.parent / "roadmap.html"
    idx.write_text(index_page(cat), encoding="utf-8")
    written.append(idx)
    for p in cat.phases:
        f = out / f"{p.slug}.html"
        f.write_text(phase_page(cat, p), encoding="utf-8")
        written.append(f)

    for f in written:
        print(f"  {f}  {f.stat().st_size // 1024} KB")
    print(f"{len(written)} pages from {CATALOGUE.name} v{cat.version}")

    reinstall_visitor_beacon()
    reinstall_social_fabs()
    reinstall_google_tag()


def reinstall_social_fabs() -> None:
    """Same reasoning as the beacon: the site owns the two floating buttons
    (WhatsApp and Instagram) and installs them on every page; a regenerated
    page has just lost them."""
    installer = Path(DEFAULT_OUT).parent.parent / "scripts" / "social_fabs.py"
    if not installer.exists():
        print(f"! social buttons installer missing at {installer}; regenerated pages have no buttons")
        return
    r = subprocess.run([sys.executable, str(installer), "--install"], capture_output=True, text=True)
    print("  social buttons: " + (r.stdout.strip().splitlines() or ["no output"])[-1])
    if r.returncode:
        print("! social buttons install reported a problem: " + r.stderr.strip()[:300])


def reinstall_google_tag() -> None:
    """Same reasoning again: the site owns the Google tag (Ads account
    AW-326386370) and installs it after <head> on every page; a regenerated
    page has just lost it."""
    installer = Path(DEFAULT_OUT).parent.parent / "scripts" / "google_tag.py"
    if not installer.exists():
        print(f"! google tag installer missing at {installer}; regenerated pages carry no Google tag")
        return
    r = subprocess.run([sys.executable, str(installer), "--install"], capture_output=True, text=True)
    print("  google tag: " + (r.stdout.strip().splitlines() or ["no output"])[-1])
    if r.returncode:
        print("! google tag install reported a problem: " + r.stderr.strip()[:300])


def reinstall_visitor_beacon() -> None:
    """A page written here has just lost the visitor beacon, because the tag is
    installed into public/ and this template does not carry it. The site owns
    the tag; re-running its installer is idempotent and covers the whole site,
    so there is no second copy of the markup to drift."""
    installer = Path(DEFAULT_OUT).parent.parent / "scripts" / "visitor_beacon.py"
    if not installer.exists():
        print(f"! visitor beacon installer missing at {installer}; "
              "regenerated pages are not counted")
        return
    r = subprocess.run([sys.executable, str(installer), "--install"],
                       capture_output=True, text=True)
    print("  visitor beacon: " + (r.stdout.strip().splitlines() or ["no output"])[-1])
    if r.returncode:
        print("! visitor beacon install reported a problem: " + r.stderr.strip()[:300])


if __name__ == "__main__":
    main()
