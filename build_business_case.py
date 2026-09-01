#!/usr/bin/env python3
"""
Single source of truth for the AI Readiness Diagnostic business case.

Rebuilds docs/BUSINESS_CASE.html and docs/AI_Readiness_Diagnostic_Business_Case.pdf
idempotently. Every number in the document is computed here so it can be
reconstructed live in a room, per feedback_cfo_defensible_numbers.

Render with:  ~/.local/bin/weasyprint docs/BUSINESS_CASE.html docs/<name>.pdf
or just:      python3 build_business_case.py

SOURCED INPUTS (primary, re-derived 2026-09-01, not taken from a prior deliverable):
  Travis rate card ..... ~/job-search/fractional_cto_profile.md section 9 (2026-08-03)
  Competitor pricing ... ~/job-search/PRODUCTISATION_STRATEGY_2026-08-27.md, marked
                         VERIFIED 2026-08-27 against trustai.es
  Statutory rate card .. Instruccion 1/2024, Agencia Digital de Andalucia, Anexo III.A
  Consulting day rates . French Senat Rapport n 578 (2021-2022), deposited 16/03/2022
  Public expert rates .. EUAA/MLA/2024/CEI/0010 Annex 2
  Spanish freelance band ~/job-search/freelance/RUNBOOK.md, found 2026-08-04

UNSOURCED INPUTS (flagged in the document at the point of use, Travis must set):
  BUILD_DAYS_*        engineering estimate, no basis
  DELIVERY_DAYS_*     delivery estimate, no basis until one assessment is run end to end
  FX EUR/USD          deliberately NOT converted anywhere
  Conversion rates    deliberately NOT asserted; the model solves for them instead
"""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)

# ----------------------------------------------------------------------------
# SOURCED: Travis's own rate card, ~/job-search/fractional_cto_profile.md s.9
# ----------------------------------------------------------------------------
DAY_RATE = 1900          # USD, card rate
DAY_FLOOR = 1500         # USD, stated floor
HOUR_RATE = 250          # USD
RETAINER_1D = 7600       # USD per month, one day a week
RETAINER_2D = 14400      # USD per month, two days a week
ASSESSMENT_CARD = 12000  # USD fixed, three weeks, ALREADY ON THE CARD

# The price Travis proposed in this session
ASSESSMENT_PROPOSED = 5000

# SOURCED: Spanish freelance AI consultant band, USD per day, found 2026-08-04
ES_BAND_LOW, ES_BAND_HIGH = 740, 1470

# ----------------------------------------------------------------------------
# UNSOURCED ESTIMATES. Every one of these is labelled in the document.
# ----------------------------------------------------------------------------
BUILD = [
    ("Hypothesis set and evidence catalogue, authored", 4),
    ("ACH engine: deterministic controller plus LangGraph elicitation loop", 4),
    ("Valuation module: CVI inputs, band arithmetic, report integration", 2),
    ("Report generator, quadrant rendering and PDF", 2),
    ("Front end, channel delivery and lead capture", 3),
    ("Backtest against six prior engagements", 1),
]
BUILD_DAYS = sum(d for _, d in BUILD)

DELIVERY_MANUAL = ASSESSMENT_CARD / DAY_RATE   # days the 12,000 price implies today
DELIVERY_ENGINE = 4.0                          # ESTIMATE, target with the engine


def usd(n, dp=0):
    return f"{n:,.{dp}f}"


# ----------------------------------------------------------------------------
# Derived arithmetic. All of it shown in the document.
# ----------------------------------------------------------------------------
build_cost_card = BUILD_DAYS * DAY_RATE
build_cost_floor = BUILD_DAYS * DAY_FLOOR

days_5k_at_card = ASSESSMENT_PROPOSED / DAY_RATE
days_5k_at_floor = ASSESSMENT_PROPOSED / DAY_FLOOR
days_5k_es_high = ASSESSMENT_PROPOSED / ES_BAND_HIGH
days_5k_es_low = ASSESSMENT_PROPOSED / ES_BAND_LOW

eff_rate_12k_manual = ASSESSMENT_CARD / DELIVERY_MANUAL
eff_rate_12k_engine = ASSESSMENT_CARD / DELIVERY_ENGINE
eff_rate_5k_engine = ASSESSMENT_PROPOSED / DELIVERY_ENGINE

contrib_12k = ASSESSMENT_CARD - (DELIVERY_ENGINE * DAY_RATE)
contrib_5k = ASSESSMENT_PROPOSED - (DELIVERY_ENGINE * DAY_RATE)
contrib_5k_lean = ASSESSMENT_PROPOSED - (2.5 * DAY_RATE)

payback_12k = build_cost_card / contrib_12k
retainer_6mo = RETAINER_1D * 6
payback_retainers = build_cost_card / retainer_6mo

CSS = """
@page {
  size: A4;
  margin: 24mm 46mm 26mm 26mm;
  @bottom-right {
    content: counter(page);
    font-family: "Bitstream Charter", Charter, Georgia, serif;
    font-size: 8.5pt; color: #8a8a8a;
  }
}
@page :first { margin: 0; @bottom-right { content: ""; } }

html { font-size: 11pt; }
body {
  font-family: "Bitstream Charter", Charter, Georgia, serif;
  line-height: 1.55; color: #1a1a1a; hyphens: none;
  text-align: left;
}
p { margin: 0 0 0.75em 0; }
p + p { text-indent: 0; }

/* ---------- cover ---------- */
.cover {
  page-break-after: always; height: 297mm; width: 210mm;
  background: #14202e; color: #f4f2ee;
  padding: 52mm 26mm 26mm 26mm; box-sizing: border-box;
  display: flex; flex-direction: column;
}
.cover .rule { width: 34mm; height: 2.5pt; background: #c9a227; margin-bottom: 12mm; }
.cover h1 {
  font-size: 30pt; line-height: 1.12; font-weight: 400;
  margin: 0 0 6mm 0; letter-spacing: -0.01em; max-width: 128mm;
}
.cover .sub {
  font-size: 12.5pt; line-height: 1.5; color: #b9c4d2;
  max-width: 120mm; margin: 0 0 auto 0;
}
.cover .meta {
  font-size: 9.5pt; color: #8fa0b4; line-height: 1.75;
  border-top: 0.5pt solid #33465e; padding-top: 5mm;
}
.cover .meta strong { color: #f4f2ee; font-weight: 400; }

/* ---------- headings ---------- */
h2 {
  font-family: "IBM Plex Sans", sans-serif;
  font-size: 13pt; font-weight: 600; letter-spacing: -0.01em;
  margin: 11mm 0 1mm 0; padding-bottom: 1.6mm;
  border-bottom: 1.5pt solid #c9a227;
  page-break-after: avoid; string-set: sect content();
}
h2 .num { color: #c9a227; margin-right: 3mm; font-weight: 600; }
h3 {
  font-family: "IBM Plex Sans", sans-serif;
  font-size: 10.5pt; font-weight: 600; margin: 6mm 0 1.5mm 0;
  page-break-after: avoid; color: #14202e;
}
h2 + p, h3 + p { margin-top: 1.5mm; }

/* ---------- margin notes in the wide right margin ---------- */
.note {
  float: right; clear: right; width: 36mm; margin-right: -40mm;
  margin-top: 0.6em; margin-bottom: 1.2em;
  font-family: "IBM Plex Sans", sans-serif;
  font-size: 7.6pt; line-height: 1.42; color: #6a6a6a;
  font-style: normal; text-align: left;
}
.note b { color: #14202e; font-weight: 600; display: block; margin-bottom: 0.8mm; }

/* ---------- emphasis blocks ---------- */
.lead {
  font-size: 12pt; line-height: 1.5; color: #14202e;
  border-left: 2.5pt solid #c9a227; padding-left: 5mm; margin: 4mm 0 6mm 0;
}
.callout {
  background: #f7f5f0; border: 0.5pt solid #e0dbd0;
  padding: 4mm 5mm; margin: 4mm 0; page-break-inside: avoid;
  font-size: 10pt; line-height: 1.5;
}
.callout p:last-child { margin-bottom: 0; }
.callout .hd {
  font-family: "IBM Plex Sans", sans-serif; font-size: 8pt;
  letter-spacing: 0.09em; text-transform: uppercase;
  color: #9a7d1a; font-weight: 600; margin-bottom: 2mm;
}
.warn { background: #fdf6f3; border-color: #e8cfc4; }
.warn .hd { color: #a8522c; }

/* ---------- tables ---------- */
table {
  width: 100%; border-collapse: collapse; margin: 3.5mm 0 5mm 0;
  font-family: "IBM Plex Sans", sans-serif; font-size: 8.6pt;
  page-break-inside: avoid;
}
th {
  text-align: left; font-weight: 600; font-size: 7.6pt;
  letter-spacing: 0.06em; text-transform: uppercase; color: #55606d;
  border-bottom: 1pt solid #14202e; padding: 0 3mm 1.6mm 0;
}
td { padding: 1.7mm 3mm 1.7mm 0; border-bottom: 0.5pt solid #e4e4e4; vertical-align: top; }
td + td, th + th { padding-left: 3mm; }
td:last-child, th:last-child { padding-right: 0; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; }
td.n { white-space: nowrap; }
table { table-layout: fixed; }
td, th { overflow-wrap: break-word; }
tr.total td { border-top: 1pt solid #14202e; border-bottom: none; font-weight: 600; }
tr.bad td { color: #a8522c; }
tr.good td.n { color: #1d6b3f; font-weight: 600; }
caption {
  caption-side: bottom; text-align: left; font-size: 7.6pt; color: #7a7a7a;
  font-family: "IBM Plex Sans", sans-serif; padding-top: 2mm; line-height: 1.4;
}

/* ---------- lists ---------- */
ul, ol { margin: 0 0 0.75em 0; padding-left: 5.5mm; }
li { margin-bottom: 1.6mm; padding-left: 1mm; }
ul.runin { list-style: none; padding-left: 0; }
ul.runin li { text-indent: -5mm; padding-left: 5mm; margin-bottom: 2.4mm; }
ul.runin li b { color: #14202e; }

.src {
  font-family: "IBM Plex Sans", sans-serif; font-size: 7.4pt;
  color: #8a8a8a; letter-spacing: 0.02em;
}
.tag {
  font-family: "IBM Plex Sans", sans-serif; font-size: 6.8pt; font-weight: 600;
  letter-spacing: 0.07em; text-transform: uppercase;
  padding: 0.5mm 1.6mm; border-radius: 1pt; vertical-align: 0.35mm;
}
.tag-v { background: #e3efe6; color: #1d6b3f; }
.tag-e { background: #fdf1e3; color: #9a6a1a; }
.tag-u { background: #f8e6e0; color: #a8522c; }
.kicker {
  font-family: "IBM Plex Sans", sans-serif; font-size: 7.8pt; font-weight: 600;
  letter-spacing: 0.1em; text-transform: uppercase; color: #9a7d1a;
  margin: 0 0 1.5mm 0; page-break-after: avoid; page-break-before: avoid;
}
h2 { page-break-before: auto; }
.eq {
  font-family: "IBM Plex Mono", monospace; font-size: 8.4pt;
  background: #f4f4f2; padding: 3mm 4mm; margin: 2.5mm 0 4mm 0;
  line-height: 1.65; border-left: 2pt solid #c9cfd6; page-break-inside: avoid;
}
"""


def build_table(head, rows, caption=None, cls="", widths=None):
    h = "".join(
        f'<th class="{"n" if isinstance(c, tuple) else ""}">{c[0] if isinstance(c, tuple) else c}</th>'
        for c in head
    )
    body = ""
    for r in rows:
        rowcls = ""
        if isinstance(r, tuple) and len(r) == 2 and isinstance(r[1], str) and r[1] in ("total", "bad", "good"):
            r, rowcls = r[0], r[1]
        cells = "".join(
            f'<td class="{"n" if isinstance(c, tuple) else ""}">{c[0] if isinstance(c, tuple) else c}</td>'
            for c in r
        )
        body += f'<tr class="{rowcls}">{cells}</tr>'
    cap = f"<caption>{caption}</caption>" if caption else ""
    cg = ""
    if widths:
        cg = "<colgroup>" + "".join(f'<col style="width:{w}">' for w in widths) + "</colgroup>"
    return f'<table class="{cls}">{cg}<thead><tr>{h}</tr></thead><tbody>{body}</tbody>{cap}</table>'


V = '<span class="tag tag-v">verified</span>'
E = '<span class="tag tag-e">estimate</span>'
U = '<span class="tag tag-u">unsourced</span>'

# ============================================================================
# DOCUMENT
# ============================================================================
HTML = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>AI Readiness Diagnostic, Business Case</title>
<style>{CSS}</style></head><body>

<div class="cover">
  <div class="rule"></div>
  <h1>The Readiness Diagnostic</h1>
  <div class="sub">A free expert system that tells a company why its AI is not
  paying off, what the problem is costing it, and converts into a paid
  assessment. Business case, cost basis and price.</div>
  <div class="meta">
    <strong>Travis Edward Dayton</strong><br>
    Prepared 1 September 2026<br>
    Internal. Decision document, not a client deliverable.<br>
    Repository: ai-readiness-diagnostic, branch docs/business-case-v1
  </div>
</div>

<h2><span class="num">01</span>The decision this document is for</h2>

<p class="lead">Whether to spend roughly {BUILD_DAYS} working days building a
diagnostic expert system that is given away free, and at what price the
engagement it feeds should be sold.</p>

<div class="note"><b>Why this matters now</b>
The three week assessment already exists on the rate card. What does not exist
is a machine that shortens it.</div>

<p>The proposal is a productised readiness assessment, three weeks, fixed fee,
aimed at small companies that have bought into AI and are not seeing the return.
Ahead of it sits a free diagnostic: a conversational tool that asks a short
series of questions and returns a scored report naming which cluster of problems
the company actually has. The free tool is the thing being built now. The
assessment is the thing being sold.</p>

<p>Two decisions are live. The first is whether the build earns its cost. The
second is the price of the assessment, and that second question turns out to
have an answer already sitting in the files, which changes the shape of the
whole case.</p>

<h2><span class="num">02</span>The finding that reframes the price question</h2>

<div class="callout warn">
  <div class="hd">This offer already exists, at more than twice the proposed price</div>
  <p>The rate card in <span class="src">~/job-search/fractional_cto_profile.md</span>
  section 9, set 3 August 2026, already carries a
  <b>three week fixed fee AI Readiness Assessment at {usd(ASSESSMENT_CARD)} USD</b>.
  It is quoted in the capability sheet, the platform signup pack, the warm
  pipeline and an EU AI Act repackaging. The same section sets a
  <b>floor of {usd(DAY_FLOOR)} USD a day</b>, with the reason written down:
  below that, "the assessment is priced like a report instead of a decision".</p>
  <p style="margin-top:2.5mm">The {usd(ASSESSMENT_PROPOSED)} figure proposed in
  this session is a {round((1 - ASSESSMENT_PROPOSED / ASSESSMENT_CARD) * 100)} percent
  cut against a price that already has a cost basis behind it. That may still be
  the right move, but it has to be a decision rather than a drift, because the
  old price is already in circulation.</p>
</div>

<p>What {usd(ASSESSMENT_PROPOSED)} buys, measured against the existing card:</p>

{build_table(
    ["Rate applied", ("Basis",), ("Days 5,000 buys",)],
    [
        ["Card day rate", (f"{usd(DAY_RATE)} USD",), (f"{days_5k_at_card:.1f}",)],
        [f"Stated floor", (f"{usd(DAY_FLOOR)} USD",), (f"{days_5k_at_floor:.1f}",)],
        ["Spanish freelance band, top", (f"{usd(ES_BAND_HIGH)} USD",), (f"{days_5k_es_high:.1f}",)],
        ["Spanish freelance band, bottom", (f"{usd(ES_BAND_LOW)} USD",), (f"{days_5k_es_low:.1f}",)],
    ],
    caption="Card and floor from the rate card, 2026-08-03. Spanish band recorded 2026-08-04: "
            "Spain and Italy freelance AI consultant rates 740 to 1,470 USD a day.",
    widths=["46%", "27%", "27%"])}

<p>Read the table as a segmentation finding rather than a pricing error. Against
his own card, {usd(ASSESSMENT_PROPOSED)} buys {days_5k_at_card:.1f} days, which is not
a three week assessment by any honest reading. Against the Spanish market band it
buys {days_5k_es_high:.1f} to {days_5k_es_low:.1f} days, which is. The same corpus
already records the conclusion this points at: at {usd(DAY_RATE)} a day he
"sits ABOVE the entire Spanish band and will lose deals on price" locally, and is
defensible in Germany, France and the United States.</p>

<div class="note"><b>The resolution</b>
Two prices for two markets, not one price argued about twice.</div>

<p><b>So the price is not one number.</b> It is
{usd(ASSESSMENT_PROPOSED)} for the Spanish small company market, where the buyer
signs personally and the band supports it, and {usd(ASSESSMENT_CARD)} for the
northern European and US market, where the existing card already holds.
Section 07 costs both.</p>

<h2><span class="num">03</span>What is actually being built</h2>

<p>A diagnostic that does not behave like a maturity questionnaire. The design
rests on one observation: business and data problems do not occur in isolation.
They travel in clusters, which means a cluster has a source and the rest are
consequences. Naming the source is the entire value, and it is what a scored
questionnaire structurally cannot do.</p>

<h3>Analysis of Competing Hypotheses as the engine</h3>

<p>The method is taken from Richards Heuer's <i>Psychology of Intelligence
Analysis</i> (Center for the Study of Intelligence, 1999), chapter 8. Instead of
asking a company to rate its own governance, the tool holds a set of competing
root cause hypotheses and asks only questions that discriminate between them.
Evidence consistent with every hypothesis is discarded, which is Heuer's own step
four. The book is United States Government work and therefore free of licensing
constraint, so it can be cited by name in the client report.</p>

<p>Classic ACH is retrospective: the analyst already holds the evidence.
Here evidence is acquired one question at a time against a finite budget of the
client's patience, so diagnosticity stops being a bookkeeping property and
becomes the rule for choosing the next question. That is the engineering
contribution, and it is what lets a fourteen question interview outperform a
sixty item form.</p>

<div class="note"><b>Licensing, flagged</b>
DAMA DMBOK is copyrighted DAMA International material. Use it as vocabulary and
cite it. Do not ship a retrieval layer over the PDF in a commercial funnel.</div>

<h3>The line that makes it an expert system rather than a wrapper</h3>

<p>The graph diagnoses. The language model only converses. Question selection,
belief update, stopping and ranking are deterministic and auditable. The model
is confined to two jobs: rendering the next question in the client's language,
and mapping a free text answer onto a discrete state. The elicitation step is
deliberately blinded to the running result, because a model that can see which
hypothesis is winning will write questions that confirm it.</p>

<div class="callout">
  <div class="hd">Precedent from the existing estate</div>
  <p>In Apostles, a prompt only rule was tried first for a comparable control and
  failed in production: the model lectured a student on Athanasius. It was
  replaced with a deterministic classify then template gate. The same lesson
  applies here. A prompt cannot enforce analytic discipline. Code can.</p>
</div>

<h3>Putting a number on it, and where that number may come from</h3>

<p>A named cause converts better than a score. A named cause with a cost attached
converts better still, and it is the difference between a report and a business
case. The framework for that is <b>Infonomics</b> (Doug Laney, Routledge 2018),
which sets out six information valuation models: three foundational, being
intrinsic, business and performance value, and three financial, being cost,
economic and market value. Using a published framework matters more than the
arithmetic, because it means the number has a citable basis rather than being
somebody's estimate.</p>

<div class="note"><b>Three books, three jobs</b>
Heuer supplies the method. DAMA supplies the vocabulary of causes. Laney supplies
the valuation of consequences. None of the three overlaps.</div>

<p><b>Only one of the six survives a free self reported interview.</b> Performance
value and economic value both require the client's actual figures, revenue with
and without the asset, measured movement in a named KPI. A fourteen question form
cannot produce those without inventing the inputs, and a confident euro figure
derived from invented inputs is precisely the value claim with no denominator
that a finance officer rejects on sight.</p>

<p>Cost value is the exception, and its inverse is stronger still. Rather than
asking what the information is worth, ask <b>what is already being spent because
it is defective</b>: headcount touching the problem, hours a week lost to it,
licence spend on tools bought to work around it, rework rate. Those are things a
company can answer about itself, and the arithmetic is short enough to print.</p>

<div class="callout">
  <div class="hd">How the number should behave in the free report</div>
  <p><b>A band, never a point.</b> A single confident figure invites a fight. A
  range with the inputs and the arithmetic printed beside it invites the prospect
  to correct the inputs, which is an argument conducted inside our framework and
  is the best place that conversation can happen.</p>
  <p style="margin-top:2.5mm"><b>Attached to the side effects, not the root
  cause.</b> The spend is visible and countable where the symptoms are. The
  recommendation points upstream. That contrast is the entire sales argument on
  one page: here is what you are paying for the symptoms, and here is the one
  thing causing them.</p>
</div>

<p>This also fixes the weakest part of the original concept. A readiness score out
of a hundred is a vanity number nobody acts on. A costed band with a named cause
behind it is a decision. Performance and economic value then become a genuine
upgrade sold with the paid engagement, where the client's real figures are on the
table, which reinforces the evidence boundary rather than blurring it.</p>

<p class="src" style="margin-top:3mm">Licensing, same treatment as DAMA: the six
model names and their definitions are widely published and can be used and cited.
The book's text cannot be reproduced or embedded in a retrieval layer.</p>

<h3>Reusable beyond this offer</h3>

<p>The engine takes a hypothesis set and an evidence catalogue and returns a
ranked posterior with a sensitivity report. Readiness is the first payload. The
same machine serves architecture forensics, technical due diligence and client
research without modification, which is the difference between building a
machine and building an artefact.</p>

<h2><span class="num">04</span>The free and paid boundary</h2>

<p>The boundary is evidence, not effort. The free tool is not a degraded version
of the paid report. It runs on self reported evidence, which Heuer classifies as
low reliability, and it produces a hypothesis. The paid engagement looks at the
actual systems and produces corroboration. That is an honest line, it is the same
epistemics being sold, and it survives a prospect asking why they should pay for
something they just got.</p>

{build_table(
    ["", "Free diagnostic", "Paid assessment"],
    [
        ["Evidence", "Self reported, fourteen questions", "Systems, data, documents, interviews"],
        ["Method", "Deterministic ACH, auditable", "Investigation against the hypothesis"],
        ["Output", "Ranked cause, quadrant map, costed band", "Corroborated finding and ninety day plan"],
        ["Valuation", "Cost value only, client's own inputs", "Performance and economic value, measured"],
        ["Marginal cost", "Local inference, near zero cash", f"{DELIVERY_ENGINE:.0f} days of attention"],
        ["Commercial role", "Qualification gate", "Wedge into the retainer"],
    ], widths=["18%", "41%", "41%"])}

<div class="callout">
  <div class="hd">The giveaway is already validated in this market</div>
  <p><b>trustai.es</b>, a Barcelona firm selling AI Act compliance, publishes
  <b>a free initial audit</b> ahead of a paid engagement priced from
  <b>EUR 14,500</b>. {V} 2026-08-27. The free qualifying diagnostic is not an
  experiment. It is the shape the local market already transacts in, and this
  build makes it cost near nothing to run at volume.</p>
</div>

<h2><span class="num">05</span>Build investment, costed</h2>

<p class="kicker">Cost basis, first</p>

{build_table(
    ["Work", ("Days",)],
    [[label, (str(d),)] for label, d in BUILD]
    + [([f"<b>Total</b>", (f"<b>{BUILD_DAYS}</b>",)], "total")],
    caption="ESTIMATE. No basis beyond judgement. The catalogue authoring line is the "
            "least certain and the one that carries the product; see section 09.",
    widths=["86%", "14%"])}

<div class="eq">
build cost at card rate  = {BUILD_DAYS} days x {usd(DAY_RATE)} USD = <b>{usd(build_cost_card)} USD</b><br>
build cost at floor      = {BUILD_DAYS} days x {usd(DAY_FLOOR)} USD = <b>{usd(build_cost_floor)} USD</b>
</div>

<p>{E} These are days of foregone billable capacity, not cash out. There is no
licence cost: the engine runs on the existing LangGraph stack and inference is
served locally on hardware already owned. The genuine operating cost of the free
tool is not cash but contention for the 4090 against render work, which is a
scheduling problem rather than a budget line.</p>

<h2><span class="num">06</span>Unit economics, per engagement</h2>

<p>The fixed price at {usd(ASSESSMENT_CARD)} implies a delivery assumption whether
or not it was ever written down:</p>

<div class="eq">
implied delivery today   = {usd(ASSESSMENT_CARD)} / {usd(DAY_RATE)} per day = <b>{DELIVERY_MANUAL:.1f} days</b><br>
target with the engine   = <b>{DELIVERY_ENGINE:.1f} days</b>  (ESTIMATE)<br>
capacity recovered       = {DELIVERY_MANUAL:.1f} - {DELIVERY_ENGINE:.1f} = {DELIVERY_MANUAL - DELIVERY_ENGINE:.1f} days
                         = {usd((DELIVERY_MANUAL - DELIVERY_ENGINE) * DAY_RATE)} USD per engagement
</div>

<div class="note"><b>The real argument</b>
On a fixed fee, margin is made by finishing sooner. That is the only thing the
engine has to do to pay for itself.</div>

<p>This is the economic function of the whole build, stated plainly: <b>on a
fixed price engagement, the machine converts delivery days into margin.</b>
Effective day rate is the number to watch, because it is what a fixed fee hides.</p>

{build_table(
    ["Scenario", ("Price",), ("Days",), ("Effective day rate",)],
    [
        ["Assessment today, manual", (usd(ASSESSMENT_CARD),), (f"{DELIVERY_MANUAL:.1f}",), (usd(eff_rate_12k_manual),)],
        (["Assessment with the engine", (usd(ASSESSMENT_CARD),), (f"{DELIVERY_ENGINE:.1f}",), (usd(eff_rate_12k_engine),)], "good"),
        (["Proposed price, same delivery", (usd(ASSESSMENT_PROPOSED),), (f"{DELIVERY_ENGINE:.1f}",), (usd(eff_rate_5k_engine),)], "bad"),
        ["Proposed price, lean delivery", (usd(ASSESSMENT_PROPOSED),), ("2.5",), (usd(ASSESSMENT_PROPOSED / 2.5),)],
    ],
    caption="Effective day rate against a stated floor of 1,500 USD. The third row breaches it.",
    widths=["36%", "17%", "13%", "34%"])}

<div class="callout warn">
  <div class="hd">The number that decides it</div>
  <p>At {usd(ASSESSMENT_PROPOSED)} with {DELIVERY_ENGINE:.0f} days of delivery the
  effective rate is <b>{usd(eff_rate_5k_engine)} USD a day</b>, below the stated
  floor of {usd(DAY_FLOOR)}. Measured against opportunity cost the engagement
  <b>loses {usd(abs(contrib_5k))} USD</b>. It only clears the floor if delivery is
  held at or under <b>{days_5k_at_floor:.1f} days</b>.</p>
  <p style="margin-top:2.5mm">Conclusion: at {usd(ASSESSMENT_PROPOSED)} the
  assessment is <b>not a profit centre</b>. It is paid marketing that happens to
  break even. That is a legitimate thing to sell, but only if it is measured as
  marketing.</p>
</div>

<h2><span class="num">07</span>Price, three positions</h2>

{build_table(
    ["Position", ("Price",), ("Delivery",), ("Contribution",), "Verdict"],
    [
        (["Hold the card", (usd(ASSESSMENT_CARD),), (f"{DELIVERY_ENGINE:.0f} d",), (usd(contrib_12k),),
          "Correct for DE, FR, US. Already evidenced against trustai.es at EUR 14,500."], "good"),
        ["Segment the price", (usd(ASSESSMENT_PROPOSED),), ("2.5 d",), (usd(contrib_5k_lean),),
         "Correct for the Spanish small company. Requires a genuinely leaner scope."],
        (["Cut to 5,000 flat", (usd(ASSESSMENT_PROPOSED),), (f"{DELIVERY_ENGINE:.0f} d",), (f"loses {usd(abs(contrib_5k))}",),
          "Underwater against the card. Abandons a price already in circulation."], "bad"),
    ], widths=["19%", "12%", "11%", "16%", "42%"])}

<h3>Recommendation</h3>

<p>Segment, and make the {usd(ASSESSMENT_PROPOSED)} engagement a
<b>credited triage</b> rather than a discounted assessment. The fee is credited
in full against the {usd(ASSESSMENT_CARD)} engagement if the client proceeds
inside sixty days. This shape is already in the productisation strategy as the
recommended downsell, it removes the objection that the cheap version cannibalises
the expensive one, and it converts a price cut into a deposit.</p>

<div class="callout">
  <div class="hd">Three prices, one ladder</div>
  <p><b>Free.</b> ACH diagnostic. Hypothesis, no corroboration. Qualification gate.<br>
  <b>{usd(ASSESSMENT_PROPOSED)} USD.</b> Credited triage, {days_5k_at_floor:.1f} days maximum,
  credited against the next step inside sixty days.<br>
  <b>{usd(ASSESSMENT_CARD)} USD.</b> Three week assessment, unchanged from the card.<br>
  <b>{usd(RETAINER_1D)} USD a month.</b> Fractional retainer. This is what the ladder is for.</p>
</div>

<h2><span class="num">08</span>Comparables</h2>

<p>Every figure below was fetched from a primary source and is dated. Currencies
are shown as published. <b>No conversion between EUR and USD is applied anywhere
in this document</b>, because no verified FX input exists here and a silent
conversion is exactly the line a finance officer probes.</p>

{build_table(
    ["Anchor", ("Published rate",), "What it is", ("Source",)],
    [
        ["trustai.es Compliance Essentials", ("EUR 14,500",), "Two to three months, up to five AI systems, Barcelona", (f"{V} 27 Aug 26",)],
        ["trustai.es Compliance as a Service", ("EUR 2,500 / mo",), "Three month minimum retainer", (f"{V} 27 Aug 26",)],
        ["Accenture, consultant day", ("EUR 2,230.98",), "French Senat Rapport n 578, 16 Mar 2022", (f"{V}",)],
        ["Citwell, consultant day", ("EUR 1,502.88",), "Same table, entry of the branded band", (f"{V}",)],
        ["Private consulting average", ("EUR 2,168.38",), "Same report, verbatim", (f"{V}",)],
        ["Arquitecto IA, Junta de Andalucia", ("EUR 52.71 / hr",), "Instruccion 1/2024 Anexo III.A, fully loaded", (f"{V}",)],
        ["EU agency senior expert, Spain", ("EUR 420 / day",), "EUAA/MLA/2024/CEI/0010 Annex 2, Group B", (f"{V}",)],
        ["Spanish freelance AI consultant", ("USD 740 to 1,470",), "Per day, market band", (f"{V} 4 Aug 26",)],
    ],
    caption="The Junta card is hourly and the Senat and EUAA figures are daily. The eight hour "
            "day convention was never verified, so do not convert between them in a client "
            "conversation. Malt figures are deliberately excluded: malt.es returned 403 and "
            "was never fetched.",
    widths=["24%", "20%", "36%", "20%"])}

<p>Read together these say one thing: <b>the channel sets the rate, not the
person.</b> The same competence is worth EUR 420 a day on a public expert panel
and EUR 2,168 under a consulting brand. Selling direct, with a named method and a
document that arrives, is what captures the difference. That is the strategic
reason the diagnostic is worth building even if it never converts a single
{usd(ASSESSMENT_PROPOSED)} engagement: it is the thing that makes a one person
practice legible as a brand.</p>

<h2><span class="num">09</span>Sensitivity, and what breaks this</h2>

<p class="kicker">Ranked by how much damage it does</p>

<ul class="runin">
<li><b>The catalogue is wrong.</b> Everything rests on the hypothesis set and the
likelihood judgements. If problems do not in fact cluster the way the model says,
the tool produces confident nonsense and the reputational cost lands on the paid
work. <i>Mitigation, and it is cheap:</i> author the matrix as a spreadsheet
before writing any code and backtest it against six engagements already delivered
(Beta, InVivo, PFG, CAO, eLearnAfrica, Molist). If it retro diagnoses those
correctly the product is real. If not, that is discovered in an afternoon instead
of after the interface.</li>

<li><b>Delivery does not compress.</b> The entire margin argument assumes the
engine cuts delivery from {DELIVERY_MANUAL:.1f} days to {DELIVERY_ENGINE:.0f}. If every
engagement stays bespoke, {usd(ASSESSMENT_CARD)} returns to break even at the card
rate and {usd(ASSESSMENT_PROPOSED)} is underwater from the first sale.
<i>This is the single least certain input in the document.</i> It cannot be
resolved by analysis, only by running one assessment end to end and recording the
hours. Do that before the price is published anywhere new.</li>

<li><b>Build runs long.</b> At {BUILD_DAYS} days the cost is
{usd(build_cost_card)}, which one retainer held six months repays
{1 / payback_retainers:.1f} times over. At double, {BUILD_DAYS * 2} days, it is
{usd(build_cost_card * 2)}, and one retainer now has to be held
{(build_cost_card * 2) / RETAINER_1D:.0f} months to cover it. <b>The build stays
worth doing at 2x</b>, which is the useful thing to know, and it stops being worth
doing at 4x. So cap it: if the matrix is not backtesting by day ten, stop.</li>

<li><b>Nobody finishes the questionnaire.</b> Completion is unknown and no rate is
asserted here. The design mitigates it structurally: the posterior is defined at
every step, so an abandoned interview still yields a partial diagnosis and a
capturable lead, which a scored form does not.</li>

<li><b>The old price is already in circulation.</b> {usd(ASSESSMENT_CARD)} appears
in the capability sheet, the platform pack, the warm pipeline and the EU AI Act
page. Publishing {usd(ASSESSMENT_PROPOSED)} without retiring or segmenting those
creates a prospect who has seen both numbers. Fix the assets in the same week the
price changes, or not at all.</li>
</ul>

<h2><span class="num">10</span>The metric this is measured on</h2>

<div class="callout warn">
  <div class="hd">Do not measure this on diagnostics completed</div>
  <p>Completions, scores delivered and PDFs generated are proxies. The stated
  objective is <b>10,000 USD a month recurring</b>, and the arithmetic already on
  record is that this is one retainer plus the Bartholdi seat, or two retainers.
  So the diagnostic is measured on <b>retainers won</b>, and nothing else.</p>
</div>

<div class="eq">
build cost                = {usd(build_cost_card)} USD<br>
one retainer, six months  = {usd(RETAINER_1D)} x 6 = {usd(retainer_6mo)} USD<br>
return on one retainer    = {usd(retainer_6mo)} / {usd(build_cost_card)} = <b>{1 / payback_retainers:.1f}x the build</b><br>
break even                = <b>{payback_retainers:.2f} of a single six month retainer</b>
</div>

<p>A single retainer client, held half a year, repays the entire build
{1 / payback_retainers:.1f} times over. That is the case in one line, and it does not
depend on selling a single {usd(ASSESSMENT_PROPOSED)} engagement. Measured on
assessments instead, payback needs
{payback_12k:.1f} sales at {usd(ASSESSMENT_CARD)}, which is a slower and less
honest way to describe the same machine.</p>

<p>No conversion rate is asserted anywhere in this document because none has been
observed. The model above solves for what is needed rather than assuming what
will happen: <b>one</b> retainer. That is the number to hold.</p>

<h2><span class="num">11</span>Deliberately still open</h2>

<ul class="runin">
<li><b>The hypothesis set itself.</b> Six to ten mutually discriminating root
causes. It does not exist yet and it is the product. Nothing else should start
before it.</li>
<li><b>Which valuation inputs the free tool asks for.</b> The framework is
settled: cost value only, from the client's own answers, expressed as a band with
the arithmetic shown. What is not settled is how many questions it costs. Every
valuation input spends a question that could have been diagnostic instead, and
the interview budget is roughly fourteen. Decide the split when the catalogue is
authored, not before.</li>
<li><b>Transport.</b> Hermes covers channels and scheduling, and its script
injection pattern matches the architecture exactly. But Telegram was already
moved out of the Hermes relay into Apostles once, for user experience reasons,
and a button driven interview will meet the same wall. Assume the primary channel
gets owned directly.</li>
<li><b>Naming.</b> Nothing here is named yet. The engine, the free tool and the
paid engagement need three names, and the free tool's name is the one that has to
survive being forwarded internally.</li>
<li><b>FX.</b> No EUR to USD rate is set. Both currencies appear as published.
Set one before any client facing page carries both.</li>
</ul>

<div class="callout">
  <div class="hd">Immediate next step, and it is not code</div>
  <p>Author the hypothesis set and evidence catalogue as a spreadsheet, then
  backtest against the six delivered engagements. One afternoon of judgement
  decides whether the remaining {BUILD_DAYS - BUILD[0][1]} days are worth
  spending. The LangGraph is the easy part and it is not the risk.</p>
</div>

</body></html>
"""


def main():
    html_path = DOCS / "BUSINESS_CASE.html"
    pdf_path = DOCS / "AI_Readiness_Diagnostic_Business_Case.pdf"
    html_path.write_text(HTML, encoding="utf-8")
    subprocess.run(
        [str(Path.home() / ".local/bin/weasyprint"), str(html_path), str(pdf_path)],
        check=True,
    )
    print(f"HTML {html_path}")
    print(f"PDF  {pdf_path}  ({pdf_path.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
