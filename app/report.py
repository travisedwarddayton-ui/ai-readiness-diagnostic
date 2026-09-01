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
  - No em dashes, no vertical bars. House rule for anything that goes out.

Rendered with WeasyPrint from the same house style as the site so the PDF and
the page are visibly the same artefact.
"""

from __future__ import annotations

import html
import io
from typing import Dict, List

from weasyprint import HTML

INK = "#0e1726"
BLUE = "#0078d4"
BLUE_LINK = "#0067b8"
MUTED = "#616161"
LINE = "#e3e3e3"
TINT = "#eff6fb"
NAVY = "#17253d"

CSS = f"""
@page {{
  size: A4;
  margin: 20mm 18mm 18mm 18mm;
  @bottom-left {{
    content: "Realtime Data Solutions  ·  realtimedata.ai";
    font-family: "Segoe UI", "DejaVu Sans", sans-serif; font-size: 7.5pt; color: #9a9a9a;
  }}
  @bottom-right {{
    content: counter(page) " of " counter(pages);
    font-family: "Segoe UI", "DejaVu Sans", sans-serif; font-size: 7.5pt; color: #9a9a9a;
  }}
}}
@page :first {{ margin-top: 0; }}

body {{
  font-family: "Segoe UI", "DejaVu Sans", sans-serif;
  font-size: 9.5pt; line-height: 1.5; color: #262626; letter-spacing: -0.01em;
}}
h1, h2, h3 {{ color: {INK}; margin: 0; letter-spacing: -0.02em; }}

.cover {{
  background: {NAVY}; color: #fff; padding: 26mm 18mm 14mm 18mm;
  margin: 0 -18mm 9mm -18mm;
}}
.cover .eyebrow {{
  font-size: 7.5pt; font-weight: 600; letter-spacing: 0.12em;
  text-transform: uppercase; color: #8fb4dd; margin-bottom: 5mm;
}}
.cover h1 {{ color: #fff; font-size: 25pt; font-weight: 600; line-height: 1.15; max-width: 15cm; }}
.cover .sub {{ color: #c3d0e2; font-size: 11pt; margin-top: 4mm; max-width: 14cm; }}
.cover .meta {{ color: #8fa8c6; font-size: 8pt; margin-top: 8mm; }}

h2 {{
  font-size: 12pt; font-weight: 600; margin: 8mm 0 2mm;
  padding-bottom: 1.5mm; border-bottom: 1.5pt solid {BLUE};
  page-break-after: avoid;
}}
h3 {{ font-size: 10pt; font-weight: 600; margin: 5mm 0 1.5mm; page-break-after: avoid; }}
p {{ margin: 0 0 2.5mm; }}
.kicker {{
  font-size: 7.5pt; font-weight: 600; letter-spacing: 0.1em;
  text-transform: uppercase; color: {BLUE_LINK}; margin-bottom: 1.5mm;
}}
.lede {{ font-size: 11pt; color: {INK}; line-height: 1.45; }}

.card {{ border: 0.6pt solid {LINE}; border-top: 2.5pt solid {BLUE}; padding: 5mm 6mm; margin: 3mm 0; }}
.card h3 {{ font-size: 15pt; margin: 0 0 2mm; }}
.tint {{ background: {TINT}; border: 0.6pt solid #cfe0fa; padding: 5mm 6mm; margin: 4mm 0; }}
.rule {{ border-left: 2.5pt solid {BLUE}; background: #f5f5f5; padding: 3.5mm 5mm; margin: 3mm 0; }}
.band {{ font-size: 19pt; font-weight: 600; color: {INK}; margin: 1.5mm 0 0.5mm; }}
.small {{ font-size: 8pt; color: {MUTED}; }}
.mono {{ font-family: "DejaVu Sans Mono", monospace; font-size: 7.5pt; line-height: 1.65; }}
pre.work {{
  font-family: "DejaVu Sans Mono", monospace; font-size: 7pt; line-height: 1.6;
  background: #fff; border: 0.6pt solid {LINE}; padding: 3.5mm 4mm; margin: 2.5mm 0 0;
  white-space: pre-wrap;
}}
table {{ width: 100%; border-collapse: collapse; font-size: 8.5pt; margin: 2.5mm 0; }}
th {{
  text-align: left; font-size: 7pt; letter-spacing: 0.07em; text-transform: uppercase;
  color: {MUTED}; font-weight: 600; border-bottom: 0.8pt solid {INK}; padding: 0 3mm 1.4mm 0;
}}
td {{ padding: 1.6mm 3mm 1.6mm 0; border-bottom: 0.5pt solid {LINE}; vertical-align: top; }}
td:last-child, th:last-child {{ text-align: right; padding-right: 0; }}

.meter {{ height: 4pt; background: #f2f2f2; margin: 2mm 0 3mm; }}
.meter i {{ display: block; height: 4pt; background: {BLUE}; }}

/* ---------- roadmap ---------- */
.phase {{
  border-left: 2.5pt solid {LINE}; padding: 0 0 4mm 6mm; margin: 0;
  page-break-inside: avoid;
}}
.phase.current {{ border-left-color: {BLUE}; }}
.phase.cleared {{ border-left-color: #cfe0fa; }}
.phase h3 {{ margin: 0 0 1mm; }}
.phase.current h3 {{ color: {BLUE_LINK}; }}
.phase .status {{
  font-size: 7pt; font-weight: 600; letter-spacing: 0.09em; text-transform: uppercase;
  color: {MUTED};
}}
.phase.current .status {{ color: {BLUE}; }}
.phase .exit {{ font-size: 8pt; color: {MUTED}; margin-top: 1.5mm; }}
.phase .yours {{ background: {TINT}; border: 0.6pt solid #cfe0fa; padding: 2.5mm 3.5mm; margin-top: 2mm; font-size: 8.5pt; }}

.footnote {{ font-size: 7.5pt; color: {MUTED}; margin-top: 6mm; border-top: 0.5pt solid {LINE}; padding-top: 3mm; }}
.cta {{ background: {NAVY}; color: #c3d0e2; padding: 6mm 7mm; margin-top: 6mm; page-break-inside: avoid; }}
.cta h3 {{ color: #fff; font-size: 13pt; margin-bottom: 2mm; }}
.cta a {{ color: #9ec8f0; }}
"""


def _e(v) -> str:
    return html.escape(str(v if v is not None else ""))


def _money(n) -> str:
    try:
        return f"{float(n):,.0f}"
    except (TypeError, ValueError):
        return "0"


def _phase_block(p: Dict) -> str:
    status = {"cleared": "Behind you", "current": "You are here", "later": "Ahead"}.get(p["status"], "")
    h = f'<div class="phase {_e(p["status"])}">'
    h += f'<div class="status">{_e(status)}</div>'
    h += f"<h3>{_e(p['name'])}</h3>"
    h += f"<p>{_e(p['becomes_possible'])}</p>"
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
    h.append('<div class="eyebrow">Readiness diagnostic</div>')
    h.append(f"<h1>{_e(p.get('name', 'No cause identified'))}</h1>")
    h.append(f'<div class="sub">{_e(p.get("summary", ""))}</div>')
    meta = f"Reference {reference}  ·  {verdict.get('questions_asked', 0)} questions answered"
    if sector:
        meta += f"  ·  {sector}"
    h.append(f'<div class="meta">{_e(meta)}</div>')
    h.append("</div>")

    # ---- what we found ----
    h.append("<h2>What we found</h2>")
    h.append(f'<div class="kicker">Most likely cause, {pct} percent</div>')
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
        h.append("<h2>Where you are on the roadmap</h2>")
        if road.get("headline"):
            h.append(f'<p class="lede">{_e(road["headline"])}</p>')
        else:
            h.append(
                f'<p class="lede">Your answers place you in {_e(road.get("current_name", ""))}.</p>'
            )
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
        h.append("<h2>What the symptoms are costing you</h2>")
        h.append('<div class="tint">')
        h.append('<div class="kicker">From your own answers, per year</div>')
        h.append(f'<div class="band">{_e(cost.get("currency", ""))} {_money(cost.get("total_low"))} '
                 f"to {_money(cost.get('total_high'))}</div>")
        if not cost.get("complete"):
            h.append('<div class="small">This is a floor. Some inputs were left blank.</div>')
        h.append(f'<pre class="work">{_e(chr(10).join(cost.get("derivation", [])))}</pre>')
        h.append(f'<p class="small" style="margin-top:2.5mm"><b>Assumptions you can change:</b> '
                 f'{_e("; ".join(cost.get("assumptions", [])))}. The range is wide because your '
                 f"inputs are ranges. Narrowing it means looking at the actual work.</p>")
        h.append("</div>")

    # ---- everything considered ----
    h.append("<h2>Every cause we considered</h2>")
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
        h.append("<h2>What this rests on</h2>")
        h.append('<p class="small">Every answer you gave, in the order it was asked. '
                 "Questions were chosen one at a time, each being the one that best separated "
                 "the possible causes given everything answered so far.</p>")
        h.append("<table><thead><tr><th>Question</th><th>Your answer</th></tr></thead><tbody>")
        for a in answers:
            h.append(f"<tr><td>{_e(' '.join(str(a.get('prompt', '')).split()))}</td>"
                     f"<td style=\"text-align:left\">{_e(a.get('label'))}</td></tr>")
        h.append("</tbody></table>")

    # ---- honesty, and the ask ----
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
        "you find that out in week one.</p>"
        '<p style="margin:0"><b>travis.dayton@realtimedata.ai</b>  ·  realtimedata.ai</p></div>'
    )
    return "".join(h)


def build_pdf(verdict: Dict, *, reference: str, sector: str = "", stop_reason: str = "") -> bytes:
    doc = build_html(verdict, reference=reference, sector=sector, stop_reason=stop_reason)
    buf = io.BytesIO()
    HTML(string=doc).write_pdf(buf)
    return buf.getvalue()
