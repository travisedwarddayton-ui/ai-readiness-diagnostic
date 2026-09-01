"""The forwardable artefact.

The whole strategy rests on this file. A result trapped in a browser tab reaches
one person; a PDF reaches whoever they send it to, which is usually the person
holding the budget. So the document is written to survive being read cold, by
someone who was not in the interview and may be sceptical:

  - Every claim says where it came from. The diagnosis names the answers it
    rests on, the cost band prints its own arithmetic, and the roadmap states
    that its ordering is a property of the domain rather than of this company.
  - It says plainly that this is self reported evidence and therefore a
    hypothesis. A document that overclaims is worse than no document, because
    the reader who catches it discounts everything else on the page.
  - It carries a way to reply on the page the reader is looking at, as tiles
    with live links rather than an address buried in a footer.

THEME. Microsoft, grounded on the live www.microsoft.com by reading computed
styles out of a headless Chromium on 2026-08-24 for the Molist proposal, reused
here verbatim rather than re derived:
  type stack   "Segoe UI Variable Text", "Segoe UI", Selawik, segoeui, ...
  body         16/24, weight 400, letter spacing -0.03em
  h1 colour    #0E1726 · nav #262626 · link and CTA #0067B8
  corners      border radius 0 everywhere
  four squares #F25022 #7FBA00 #00A4EF #FFB900
Segoe UI is not licensed on this box, so the document sets SELAWIK, Microsoft's
own metric compatible open release (github.com/microsoft/Selawik 1.01) installed
at ~/.local/share/fonts/selawik, and the PDF renders offline from it.

COPY RULE, hard: no em dashes, no vertical bars, no punctuation hyphens in
visible text. Separators are middots.
"""

from __future__ import annotations

import html
import io
from typing import Dict, List

from weasyprint import HTML

# ---------------------------------------------------------------------------
# Contact. Every value here is from ~/.claude memory reference_travis_contact,
# which names itself the source of record. Do not reconstruct these from
# anywhere else, and do not substitute the personal gmail address.
# ---------------------------------------------------------------------------
NAME = "Travis Dayton"
ROLE = "Data and AI architecture · Barcelona"
EMAIL = "travis.dayton@realtimedata.ai"
SITE = "realtimedata.ai"
WHATSAPP_DISPLAY = "+34 695 651 093"
WHATSAPP_URL = "https://wa.me/34695651093"
LINKEDIN_HANDLE = "in/travisdayton"
LINKEDIN_URL = "https://www.linkedin.com/in/travisdayton"
INSTAGRAM_HANDLE = "real_time_data_solutions"
INSTAGRAM_URL = "https://www.instagram.com/real_time_data_solutions"

# Brand colours of the destinations, so a tile is recognisable before it is read.
C_WHATSAPP = "#25D366"
C_LINKEDIN = "#0A66C2"
C_INSTAGRAM = "#E4405F"
C_MAIL = "#0067B8"

# Simple Icons glyphs, 24x24 viewBox, drawn white on a colour tile.
ICONS = {
    "whatsapp": "M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z",
    "linkedin": "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z",
    "instagram": "M12 0C8.74 0 8.333.015 7.053.072 5.775.132 4.905.333 4.14.63c-.789.306-1.459.717-2.126 1.384S.935 3.35.63 4.14C.333 4.905.131 5.775.072 7.053.012 8.333 0 8.74 0 12s.015 3.667.072 4.947c.06 1.277.261 2.148.558 2.913.306.788.717 1.459 1.384 2.126.667.666 1.336 1.079 2.126 1.384.766.296 1.636.499 2.913.558C8.333 23.988 8.74 24 12 24s3.667-.015 4.947-.072c1.277-.06 2.148-.262 2.913-.558.788-.306 1.459-.718 2.126-1.384.666-.667 1.079-1.335 1.384-2.126.296-.765.499-1.636.558-2.913.06-1.28.072-1.687.072-4.947s-.015-3.667-.072-4.947c-.06-1.277-.262-2.149-.558-2.913-.306-.789-.718-1.459-1.384-2.126C21.319 1.347 20.651.935 19.86.63c-.765-.297-1.636-.499-2.913-.558C15.667.012 15.26 0 12 0zm0 2.16c3.203 0 3.585.016 4.85.071 1.17.055 1.805.249 2.227.415.562.217.96.477 1.382.896.419.42.679.819.896 1.381.164.422.36 1.057.413 2.227.057 1.266.07 1.646.07 4.85s-.015 3.585-.074 4.85c-.061 1.17-.256 1.805-.421 2.227-.224.562-.479.96-.899 1.382-.419.419-.824.679-1.38.896-.42.164-1.065.36-2.235.413-1.274.057-1.649.07-4.859.07-3.211 0-3.586-.015-4.859-.074-1.171-.061-1.816-.256-2.236-.421-.569-.224-.96-.479-1.379-.899-.421-.419-.69-.824-.9-1.38-.165-.42-.359-1.065-.42-2.235-.045-1.26-.061-1.649-.061-4.844 0-3.196.016-3.586.061-4.861.061-1.17.255-1.814.42-2.234.21-.57.479-.96.9-1.381.419-.419.81-.689 1.379-.898.42-.166 1.051-.361 2.221-.421 1.275-.045 1.65-.06 4.859-.06l.045.03zm0 3.678a6.162 6.162 0 100 12.324 6.162 6.162 0 100-12.324zM12 16c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm7.846-10.405a1.441 1.441 0 01-2.88 0 1.44 1.44 0 012.88 0z",
    "mail": "M1.5 4.5h21v15h-21v-15zm1.8 1.8v.55l8.7 5.44 8.7-5.44V6.3H3.3zm17.4 3.06l-8.7 5.44-8.7-5.44V17.7h17.4V9.36z",
}

INK = "#000000"
HEAD = "#0E1726"
NAV = "#262626"
BLUE = "#0067B8"
GREY = "#605E5C"
LINE = "#D2D0CE"
HAIR = "#E9E8E7"
WASH = "#F2F2F2"
SQUARES = ("#F25022", "#7FBA00", "#00A4EF", "#FFB900")

CSS = f"""
@page {{
  size: A4;
  margin: 18mm 16mm 16mm 16mm;
  @bottom-left {{
    content: "Realtime Data Solutions  ·  {SITE}";
    font-family: Selawik, "Segoe UI", sans-serif; font-size: 7.5pt; color: {GREY};
  }}
  @bottom-right {{
    content: counter(page) " of " counter(pages);
    font-family: Selawik, "Segoe UI", sans-serif; font-size: 7.5pt; color: {GREY};
  }}
}}
@page :first {{ margin-top: 0; }}

* {{ box-sizing: border-box; border-radius: 0; }}
body {{
  font-family: "Segoe UI Variable Text", "Segoe UI", Selawik, segoeui,
               "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 9.5pt; line-height: 1.5; font-weight: 400;
  letter-spacing: -0.03em; color: {INK};
}}
h1, h2, h3, h4 {{ color: {HEAD}; margin: 0; letter-spacing: -0.025em; }}
a {{ color: {BLUE}; text-decoration: none; }}

/* the four squares, microsoft's own masthead device */
.rule4 {{ display: flex; height: 5px; margin: 0 0 16px; }}
.rule4 i {{ flex: 1; }}

/* ---------- cover ---------- */
.cover {{ padding: 16mm 0 8mm; border-bottom: 1px solid {HAIR}; margin-bottom: 7mm; }}
.kicker {{
  font-size: 8pt; font-weight: 600; letter-spacing: 0; color: {BLUE};
  text-transform: uppercase; margin: 0 0 8px;
}}
.cover h1 {{ font-size: 30pt; line-height: 1.1; font-weight: 400; max-width: 16cm; }}
.cover .sub {{ font-size: 12pt; line-height: 1.4; color: {NAV}; margin-top: 5mm; max-width: 15cm; }}
.cover .meta {{ font-size: 8.5pt; color: {GREY}; margin-top: 7mm; }}

h2 {{
  font-size: 15pt; font-weight: 600; margin: 9mm 0 3mm;
  page-break-after: avoid;
}}
h2 .bar {{ display: block; width: 34px; height: 3px; background: {BLUE}; margin-bottom: 3mm; }}
h3 {{ font-size: 10.5pt; font-weight: 600; margin: 5mm 0 1.5mm; page-break-after: avoid; }}
p {{ margin: 0 0 2.5mm; }}
.lede {{ font-size: 12pt; line-height: 1.35; color: {HEAD}; font-weight: 400; }}
.small {{ font-size: 8pt; color: {GREY}; }}

/* ---------- tiles ---------- */
.tiles {{ display: flex; flex-wrap: wrap; gap: 3mm; margin: 4mm 0; }}
.tile {{
  flex: 1 1 0; min-width: 38mm; background: {WASH}; border: 1px solid {HAIR};
  padding: 4mm 4.5mm; page-break-inside: avoid;
}}
.tile .lab {{
  font-size: 7pt; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase;
  color: {GREY}; margin-bottom: 1.5mm;
}}
.tile .big {{ font-size: 17pt; font-weight: 600; color: {HEAD}; line-height: 1.1; }}
.tile .val {{ font-size: 9pt; color: {NAV}; }}

.stat {{ background: {BLUE}; border-color: {BLUE}; }}
.stat .lab, .stat .big, .stat .val {{ color: #fff; }}

.rule {{ border-left: 3px solid {BLUE}; background: {WASH}; padding: 3.5mm 5mm; margin: 3mm 0; }}
.band {{ font-size: 21pt; font-weight: 600; color: {HEAD}; margin: 1.5mm 0 0.5mm; }}
pre.work {{
  font-family: Consolas, "DejaVu Sans Mono", monospace; font-size: 7pt; line-height: 1.6;
  background: #fff; border: 1px solid {HAIR}; padding: 3.5mm 4mm; margin: 2.5mm 0 0;
  white-space: pre-wrap; letter-spacing: 0;
}}
table {{ width: 100%; border-collapse: collapse; font-size: 8.5pt; margin: 2.5mm 0; }}
th {{
  text-align: left; font-size: 7pt; letter-spacing: 0.06em; text-transform: uppercase;
  color: {GREY}; font-weight: 600; border-bottom: 1px solid {HEAD}; padding: 0 3mm 1.4mm 0;
}}
td {{ padding: 1.6mm 3mm 1.6mm 0; border-bottom: 1px solid {HAIR}; vertical-align: top; }}
td:last-child, th:last-child {{ text-align: right; padding-right: 0; }}
.meter {{ height: 4pt; background: {HAIR}; margin: 2mm 0 3mm; }}
.meter i {{ display: block; height: 4pt; background: {BLUE}; }}

/* ---------- roadmap ---------- */
.phase {{ border-left: 3px solid {HAIR}; padding: 0 0 4mm 6mm; page-break-inside: avoid; }}
.phase.current {{ border-left-color: {BLUE}; }}
.phase.cleared {{ border-left-color: #9BC7EA; }}
.phase h3 {{ margin: 0 0 1mm; }}
.phase.current h3 {{ color: {BLUE}; }}
.phase .status {{
  font-size: 7pt; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: {GREY};
}}
.phase.current .status {{ color: {BLUE}; }}
.phase .exit {{ font-size: 8pt; color: {GREY}; margin-top: 1.5mm; }}
.phase .exit b {{ color: {NAV}; }}
.phase .yours {{ background: {WASH}; border: 1px solid {HAIR}; padding: 2.5mm 3.5mm; margin-top: 2mm; font-size: 8.5pt; }}

/* ---------- contact ---------- */
.contact {{ margin-top: 7mm; page-break-inside: avoid; }}
.ctiles {{ display: flex; gap: 3mm; margin: 4mm 0 0; }}
.ct {{ flex: 1 1 0; border: 1px solid {HAIR}; page-break-inside: avoid; }}
.ct .cap {{ padding: 4mm 4mm 3mm; text-align: center; }}
.ct .ico {{ height: 13mm; display: block; text-align: center; padding-top: 3.4mm; }}
.ct .who {{ font-size: 9pt; font-weight: 600; color: {HEAD}; margin-top: 1mm; }}
.ct .handle {{ font-size: 7.5pt; color: {GREY}; letter-spacing: 0; }}
.card {{ border: 1px solid {LINE}; padding: 5mm 6mm; }}
.card .nm {{ font-size: 13pt; font-weight: 600; color: {HEAD}; }}
.card .rl {{ font-size: 9pt; color: {GREY}; }}

.footnote {{ font-size: 7.5pt; color: {GREY}; margin-top: 6mm; border-top: 1px solid {HAIR}; padding-top: 3mm; }}
.cta {{ background: {HEAD}; color: #D6DEE8; padding: 6mm 7mm; margin-top: 6mm; page-break-inside: avoid; }}
.cta h3 {{ color: #fff; font-size: 14pt; margin-bottom: 2mm; }}
.cta a {{ color: #7FBEEF; }}
"""


def _e(v) -> str:
    return html.escape(str(v if v is not None else ""))


def _money(n) -> str:
    try:
        return f"{float(n):,.0f}"
    except (TypeError, ValueError):
        return "0"


def _squares() -> str:
    return '<div class="rule4">' + "".join(
        f'<i style="background:{c}"></i>' for c in SQUARES
    ) + "</div>"


def _icon(key: str, colour: str, size: int = 22) -> str:
    return (
        f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" '
        f'xmlns="http://www.w3.org/2000/svg"><path fill="{colour}" d="{ICONS[key]}"/></svg>'
    )


def _contact_tile(key: str, colour: str, who: str, handle: str, url: str) -> str:
    return (
        f'<a class="ct" href="{_e(url)}"><div class="cap">'
        f'<span class="ico">{_icon(key, colour, 24)}</span>'
        f'<div class="who">{_e(who)}</div>'
        f'<div class="handle">{_e(handle)}</div>'
        f"</div></a>"
    )


def contact_block() -> str:
    h = ['<div class="contact">']
    h.append('<h2><span class="bar"></span>Talk to me</h2>')
    h.append('<div class="card">')
    h.append(f'<div class="nm">{_e(NAME)}</div>')
    h.append(f'<div class="rl">{_e(ROLE)}</div>')
    h.append(
        f'<div class="rl" style="margin-top:2mm">'
        f'<a href="mailto:{_e(EMAIL)}">{_e(EMAIL)}</a>  ·  '
        f'<a href="https://{_e(SITE)}">{_e(SITE)}</a></div>'
    )
    h.append('<div class="ctiles">')
    h.append(_contact_tile("whatsapp", C_WHATSAPP, "WhatsApp", WHATSAPP_DISPLAY, WHATSAPP_URL))
    h.append(_contact_tile("linkedin", C_LINKEDIN, "LinkedIn", LINKEDIN_HANDLE, LINKEDIN_URL))
    h.append(_contact_tile("instagram", C_INSTAGRAM, "Instagram", INSTAGRAM_HANDLE, INSTAGRAM_URL))
    h.append(_contact_tile("mail", C_MAIL, "Email", "straight to my inbox", f"mailto:{EMAIL}"))
    h.append("</div></div></div>")
    return "".join(h)


def _phase_block(p: Dict) -> str:
    status = {"cleared": "Behind you", "current": "You are here", "later": "Ahead"}.get(p["status"], "")
    h = f'<div class="phase {_e(p["status"])}">'
    h += f'<div class="status">{_e(status)}</div>'
    h += f"<h3>{_e(p['name'])}</h3>"
    h += f"<p>{_e(p['becomes_possible'])}</p>"
    if p.get("outcome_artefact"):
        h += (f'<div class="exit"><b>You end up with:</b> {_e(p["outcome_artefact"])}. '
              f'{_e(p.get("outcome_what", ""))}</div>')
    h += f'<div class="exit"><b>Done when:</b> {_e(p["exit_condition"])}</div>'
    if p["status"] != "cleared":
        h += f'<div class="exit"><b>Skipping it costs:</b> {_e(p["skipping_costs"])}</div>'
    if p["causes"]:
        h += '<div class="yours"><b>Showing in your answers:</b> '
        h += "; ".join(f"{_e(c['name'])} ({round(c['probability'] * 100)}%)" for c in p["causes"])
        first = p["causes"][0].get("first_move", "")
        if first:
            h += f'<br><b>Start with:</b> {_e(" ".join(first.split()))}'
        h += "</div>"
    return h + "</div>"


def build_html(verdict: Dict, *, reference: str, sector: str = "", stop_reason: str = "") -> str:
    p = verdict.get("primary") or {}
    co = verdict.get("co_travelling") or {}
    cost = verdict.get("cost_value") or {}
    road = verdict.get("roadmap") or {}
    causes = verdict.get("causes") or []
    answers = verdict.get("answers") or []
    pct = round(float(p.get("probability", 0)) * 100)

    h: List[str] = [f"<style>{CSS}</style>"]

    # ---- cover ----
    h.append('<div class="cover">')
    h.append(_squares())
    h.append('<div class="kicker">Readiness diagnostic</div>')
    h.append(f"<h1>{_e(p.get('name', 'No cause identified'))}</h1>")
    h.append(f'<div class="sub">{_e(p.get("summary", ""))}</div>')
    meta = f"Reference {reference}  ·  {verdict.get('questions_asked', 0)} questions answered"
    if sector:
        meta += f"  ·  {sector}"
    h.append(f'<div class="meta">{_e(meta)}</div>')
    h.append("</div>")

    # ---- headline tiles ----
    h.append('<div class="tiles">')
    h.append(f'<div class="tile stat"><div class="lab">Most likely cause</div>'
             f'<div class="big">{pct}%</div><div class="val">{_e(p.get("name", ""))}</div></div>')
    if co:
        h.append(f'<div class="tile"><div class="lab">Travels with it</div>'
                 f'<div class="big">{round(float(co.get("probability", 0)) * 100)}%</div>'
                 f'<div class="val">{_e(co.get("name", ""))}</div></div>')
    if road.get("current_name"):
        h.append(f'<div class="tile"><div class="lab">Roadmap position</div>'
                 f'<div class="big" style="font-size:13pt">{_e(road["current_name"])}</div>'
                 f'<div class="val">of {len(road.get("phases", []))} phases</div></div>')
    if cost.get("total_high"):
        h.append(f'<div class="tile"><div class="lab">Costing you, a year</div>'
                 f'<div class="big" style="font-size:13pt">{_e(cost.get("currency", ""))} '
                 f'{_money(cost.get("total_low"))} to {_money(cost.get("total_high"))}</div>'
                 f'<div class="val">from your own answers</div></div>')
    h.append("</div>")

    # ---- what we found ----
    h.append('<h2><span class="bar"></span>What we found</h2>')
    h.append(f'<div class="meter"><i style="width:{pct}%"></i></div>')
    h.append(f"<p><b>What tends to travel with it.</b> {_e(p.get('consequence', ''))}</p>")
    if co:
        h.append(
            f"<p><b>Second most likely, and worth reading as a pair: {_e(co.get('name'))}</b> "
            f"at {round(float(co.get('probability', 0)) * 100)} percent. Problems rarely arrive "
            f"alone, and these two usually share a root.</p>"
        )
    h.append(f'<div class="rule"><div class="kicker">The first move</div>'
             f'<p style="margin:0">{_e(" ".join(str(p.get("first_move", "")).split()))}</p></div>')

    # ---- the roadmap ----
    if road.get("phases"):
        h.append('<h2><span class="bar"></span>Where you are on the roadmap</h2>')
        if road.get("headline"):
            h.append(f'<p class="lede">{_e(road["headline"])}</p>')
        else:
            h.append(f'<p class="lede">Your answers place you in {_e(road.get("current_name", ""))}.</p>')
        h.append(
            '<p class="small">The five phases below are the same for every company. '
            "The ordering is a property of the work, not of your business: each phase is what "
            "makes the next one hold. What is specific to you is which phase you are in, and "
            "that comes from your answers.</p>"
        )
        for ph in road["phases"]:
            h.append(_phase_block(ph))

    # ---- the cost ----
    if cost.get("total_high"):
        h.append('<h2><span class="bar"></span>What the symptoms are costing you</h2>')
        h.append(f'<div class="band">{_e(cost.get("currency", ""))} {_money(cost.get("total_low"))} '
                 f"to {_money(cost.get('total_high'))} a year</div>")
        if not cost.get("complete"):
            h.append('<div class="small">This is a floor. Some inputs were left blank.</div>')
        h.append(f'<pre class="work">{_e(chr(10).join(cost.get("derivation", [])))}</pre>')
        h.append(f'<p class="small" style="margin-top:2.5mm"><b>Assumptions you can change:</b> '
                 f'{_e("; ".join(cost.get("assumptions", [])))}. The range is wide because your '
                 f"inputs are ranges. Narrowing it means looking at the actual work.</p>")

    # ---- everything considered ----
    h.append('<h2><span class="bar"></span>Every cause we considered</h2>')
    h.append("<table><thead><tr><th>Cause</th><th>Phase</th><th>Where it sits</th>"
             "<th>Likelihood</th></tr></thead><tbody>")
    phase_names = {ph["index"]: ph["name"] for ph in road.get("phases", [])}
    for c in causes:
        h.append(
            f"<tr><td>{_e(c['name'])}</td>"
            f"<td>{_e(phase_names.get(c.get('phase'), ''))}</td>"
            f"<td>{_e(c.get('layer'))} · {_e(c.get('domain'))}</td>"
            f"<td>{round(float(c.get('probability', 0)) * 100)}%</td></tr>"
        )
    h.append("</tbody></table>")

    # ---- what it rests on ----
    if answers:
        h.append('<h2><span class="bar"></span>What this rests on</h2>')
        h.append('<p class="small">Every answer you gave, in the order it was asked. '
                 "Questions were chosen one at a time, each being the one that best separated "
                 "the possible causes given everything answered so far.</p>")
        h.append("<table><thead><tr><th>Question</th><th>Your answer</th></tr></thead><tbody>")
        for a in answers:
            h.append(f"<tr><td>{_e(' '.join(str(a.get('prompt', '')).split()))}</td>"
                     f"<td style=\"text-align:left\">{_e(a.get('label'))}</td></tr>")
        h.append("</tbody></table>")

    # ---- honesty, the ask, and how to reply ----
    h.append(
        '<div class="footnote">'
        "<b>How much weight this carries.</b> This is built entirely from what you told us "
        "about yourselves, which is the least reliable class of evidence there is. It is a "
        "hypothesis, not a finding. Confirming it means looking at the actual systems, data "
        "and documents, and that is a different exercise. "
        f"We stopped after {verdict.get('questions_asked', 0)} questions because "
        f"{_e(stop_reason or 'the answer had settled')}. "
        "The method is Analysis of Competing Hypotheses, from Richards Heuer, Psychology of "
        "Intelligence Analysis (Center for the Study of Intelligence, 1999). The cost figure "
        "follows the cost value model in Doug Laney, Infonomics (Routledge, 2018). The "
        "reasoning is arithmetic rather than a language model, so the same answers always "
        "produce the same result."
        "</div>"
    )
    h.append(
        '<div class="cta"><h3>If you want it confirmed</h3>'
        "<p>A fixed fee assessment that tests this against your real systems and ends in a "
        "ninety day plan you own whether or not we carry on. If we are wrong about the cause, "
        "you find that out in week one.</p></div>"
    )
    h.append(contact_block())
    return "".join(h)


def build_pdf(verdict: Dict, *, reference: str, sector: str = "", stop_reason: str = "") -> bytes:
    doc = build_html(verdict, reference=reference, sector=sector, stop_reason=stop_reason)
    buf = io.BytesIO()
    HTML(string=doc).write_pdf(buf)
    return buf.getvalue()
