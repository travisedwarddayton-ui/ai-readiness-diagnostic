# Build state, 1 September 2026

Live. Free diagnostic at **https://realtimedata.ai/diagnostic**, engine at
**https://diagnostic.realtimedata.ai**, running on the local 4090.

## What runs

| Piece | Where | State |
|---|---|---|
| ACH engine | `engine/` | 29 tests green, no LLM dependency |
| Catalogue | `catalogues/ai_readiness_v1.yaml` | 8 causes, 18 diagnostic, 4 valuation |
| CVI valuation | `engine/cvi.py` | cost value only, bands, arithmetic printed |
| Turn graph | `app/graph.py` | LangGraph imperative, 2 model tasks |
| Service | systemd user unit `readiness-diagnostic` | :8146, Restart=always |
| Page | `realtimedata-site/public/diagnostic.html` | deployed to Firebase |
| Tunnel | apostles tunnel `2861720e` | ingress before the catch all |
| Persistence | `RealtimeData.rdx_sessions` / `rdx_answers` | registered in `re_catalog` |

## Measured, not assumed

- Full interview against `qwen3-30b`: **10 questions, 11 seconds**, on a card
  also holding 23.1 GB of weights.
- Every messy free text answer classified correctly on the first pass
  ("no chance, you have to ask Javier" -> `no`; "about eight months now with no
  decision" -> `over_six`).
- Live production run in headless Chromium: verdict, quadrant SVG, cost band and
  all eight ranked causes render, **zero console errors**.
- 4 diagnostics persisted, 40 answer rows, no verbatim text in the store.
- 8/8 planted causes recovered by the deterministic engine.

## Two real bugs, both fixed at the class level

1. **YAML 1.1 booleans.** A bare `- id: no` parsed as `False` and became the
   string `"False"`, which then never matched an answer. Numeric band ids like
   `3_6` parsed as the integer `36`. Fixed by a loader guard that rejects any non
   string id with an actionable message, not by quoting one line. The guard then
   caught the second instance on its own.
2. **`no_baseline` was triple counted.** Three items ("no measured cost", "no
   costed case", "no written target") are one fact asked three ways, and naive
   Bayes counted each at full weight, so a company whose real problem was
   `tool_before_problem` was diagnosed `no_baseline`. Corrected in the
   likelihoods per the catalogue's own authoring rule on correlated evidence.
   All eight scenarios pass after the change, so it was not a fix aimed at one
   test.

## Known weaknesses, named

- **The catalogue is UNVALIDATED.** Planted scenario recovery proves the
  arithmetic, not the priors. The gate before this is shown to a prospect is the
  backtest against Beta, InVivo, PFG, CAO, eLearnAfrica and Molist. Until then
  the numbers on the page are authored judgement wearing a probability.
- **`tool_before_problem` is weakly identified.** It wins its scenario at only
  p=0.28 and consumes the full question budget, because only two items point at
  it hard. It needs two or three more discriminating items.
- **The interview can end at six diagnostic questions.** That is the stopping
  rule working, but it may read as thin to a visitor. Watch real completions
  before adjusting `min_questions`.
- **Nothing emails the visitor.** There is no PDF and no lead nurture. A
  completed diagnostic sits in the lakehouse and the visitor is pointed at
  `/#contact`.
- **The page is not linked from anywhere.** It is deliberately not added to the
  homepage nav; that copy is curated and the decision is Travis's.
- **`re_catalog` is written by two services.** Both use `merge_insert` keyed on
  `entity` so neither clobbers the other today, but nothing enforces that.

## Operational notes

- vLLM was **down** when this session started (`vllm-chat.service` inactive,
  nothing on :8000). Started via systemd; it now holds 23.1 GB. If the renderer
  needs the card, this service degrades honestly: elicitation falls back to the
  authored question wording and interpretation falls back to abstention, so the
  interview still completes, just in blunter English.
- The service unit is a **user** unit. `User=` and `PrivateTmp=` are not
  available there and caused `status=216/GROUP` until removed. `systemctl --user
  daemon-reload` is safe; the system manager reload is the one that revokes
  `--gpus` from running containers.
- The local resolver on this box caches the negative lookup for a new subdomain.
  `curl --resolve` past it rather than concluding the tunnel is broken.

## Next

1. Backtest the catalogue against the six delivered engagements. This is the
   gate, and it is judgement work, not code.
2. Add discriminating evidence for `tool_before_problem`.
3. Decide whether the result is emailed as a PDF, which is what makes it
   forwardable inside a prospect company.

---

# Update, same day: roadmap and PDF

## What changed

**Phases are now the precedence relation.** The catalogue defines five phases
(Own it, Find it, Agree it, Trace it, Ship it), each cause is assigned to one,
and because phases are totally ordered there is no separate dependency graph
between causes to keep in sync. The ordering is a property of the work, not of
any client, which is exactly why it can be published free.

**Position is the earliest live phase, not the likeliest cause.** A phase 0
problem at twelve percent beats a phase 4 problem at seventy, because the later
work does not hold without the earlier. That single rule produces the sentence
the page exists to deliver:

> You are in Phase 1, and carrying problems from Phase 2. The later work will
> not hold until the earlier phase is closed.

**There is now something forwardable.** `GET /report/<session>.pdf` renders a
four page A4 report with WeasyPrint: the cause, the roadmap with the reader's
position marked, the cost band with its arithmetic, every cause considered, and
every answer given. That was the most expensive gap in the previous state doc
and it is closed.

## Verified

- 61 tests green, up from 29.
- Live production run in headless Chromium: five phases render, the you-are-here
  marker lands on the right phase, two cause callouts appear, the PDF downloads
  as a named four page file, zero console errors.
- Report asserted to contain both citations, every answer given, the cost
  arithmetic, the "hypothesis, not a finding" disclaimer, and no em dashes or
  bars.

## Deliberate choices worth not relitigating

- **The whole roadmap is given away, phases and all.** An earlier draft withheld
  scope on the theory that the plan was the paid deliverable. It is not:
  execution is. Withholding the plan protects nothing and costs the forwarding.
- **No per step cost savings.** Attributing "phase 1 saves you 14,000" would be
  a fabricated number and the first thing a finance officer would ask to see
  derived. The band stays whole and attached to the symptoms.
- **No durations or effort estimates anywhere.** Sizing is the thing being sold.
- **The report says plainly that it is a hypothesis built from self reported
  evidence.** A document that overclaims is worse than no document, because the
  reader who catches it discounts everything else on the page.

## Still open

- The PDF link dies with the session, about two hours. Results are not
  regenerated from the lakehouse. Fine while the PDF is the artefact that gets
  forwarded rather than the link, but it means a bookmarked link 404s.
- Nothing is emailed. The visitor must download in the moment or lose it, and no
  address is captured, so there is still no way to follow up on a completed
  diagnostic.
- The page is still linked from nowhere.
- The catalogue, now including the phase assignments, remains UNVALIDATED.

---

# Update: Microsoft theme and contact tiles in the PDF

The report is now on the **Microsoft house theme**, reused verbatim from the
Molist proposal rather than re derived: it was grounded on the live
www.microsoft.com by reading computed styles out of a headless Chromium on
2026-08-24. Tokens are h1 `#0E1726`, nav `#262626`, link and CTA `#0067B8`,
border radius 0 everywhere, and the four masthead squares
`#F25022 #7FBA00 #00A4EF #FFB900`.

**Segoe UI is not licensed on this box**, so the document sets SELAWIK,
Microsoft's own metric compatible open release, installed at
`~/.local/share/fonts/selawik`. Verified embedded in the output: the PDF carries
`Selawik`, `Selawik-Semi-Bold` and `Selawik-Bold` subsets and renders offline.

Layout is tiles, which is the Microsoft device: a stat row across the top
carrying the cause, the co travelling cause, the roadmap position and the cost
band, then a contact tile grid at the end.

## Contact, and where each value came from

All from `reference_travis_contact`, which names itself the source of record.
Nothing here was reconstructed from elsewhere, and the personal gmail address is
deliberately absent.

| | Shown | Links to |
|---|---|---|
| WhatsApp | +34 695 651 093 | `https://wa.me/34695651093` |
| LinkedIn | in/travisdayton | `https://www.linkedin.com/in/travisdayton` |
| Instagram | real_time_data_solutions | `https://www.instagram.com/real_time_data_solutions` |
| Email | straight to my inbox | `mailto:travis.dayton@realtimedata.ai` |

Instagram was **not** in the corpus anywhere and came from Travis directly on
2026-09-01. The others were verified against `~/job-search` and `~/clients`
before use, LinkedIn appearing eleven times consistently.

## Verified

All four links are real PDF link annotations and were confirmed **in a file
downloaded from the live site**, not in a local build. They do not appear in a
raw byte grep because WeasyPrint writes compressed object streams; decompress
the streams before concluding the links are missing.

Icons are Simple Icons glyph paths drawn inline as SVG in each destination's own
brand colour, so nothing is fetched at render time and the PDF stays offline.

---

# Update: the roadmap decomposed into training pages

Live at **realtimedata.ai/roadmap** plus one page per phase.

## Form, and where it came from

Structure taken from **acquisition.com/training**, read live in a headless
Chromium on 2026-09-01 rather than recalled. What that page does, and what was
copied:

- one page per stage rather than one long page, so each is a separate landing
- a persistent left rail listing the whole ladder with the current rung
  highlighted, on every page
- an explicit self identification cue per stage. Hormozi uses employee bands,
  "(0-1)", "(5-9)". Our phases are not about size, so the equivalent is **three
  observable symptoms** per phase, drawn from the same evidence the diagnostic
  asks about.
- one loud call to action to the personalised version, repeated on every page
- a resources block

**The skin was not copied.** Their purple and black is their brand. These pages
use the Microsoft house style already grounded for this estate.

## The thing that keeps it honest

All six pages are **generated** from the catalogue by
`scripts/build_roadmap_pages.py`. A phase is defined once, in the YAML, and the
diagnostic, the PDF and the website all read that one definition. Rewording a
move means editing the YAML and re running the script. The generated HTML must
never be hand edited.

Phase content was extended to carry the decomposition: `short`, `slug`,
`you_are_here_if` (3), `mistake`, and `moves` (4, each with a `what` and a
`done_when`). The loader rejects a move missing any of the three fields.

## The loop that now exists

    /roadmap  ->  read the generic ladder, free, forever
       |
       +->  /diagnostic  ->  which rung am I actually on
                 |
                 +->  result page links each phase back into /roadmap/<slug>
                 +->  PDF with the roadmap, the cost band and contact tiles

## Verified live

- All seven URLs return 200 with the right titles.
- The diagnostic result renders all five phase headings as links to
  `/roadmap/own-it` ... `/roadmap/ship-it`, and following the current one lands
  on the right page with the correct rail rung highlighted.
- Phase page renders 4 moves and 3 signals, no console errors.
- No horizontal overflow at 1440 or 390.

## Still open, unchanged

Still nothing emailed, still no address captured, still linked from nowhere on
the apex, and the catalogue including the phase copy remains UNVALIDATED.

---

# Update: a downloaded report reaches a person

`GET /report/<session>.pdf` now mails the report to the studio, once per
session, with the PDF attached and the whole finding repeated in the body so it
is readable on a phone without opening anything.

## Posture, and it is the opposite of the lakehouse write

- **Fail open.** The send runs as a FastAPI background task and every exception
  is swallowed. The visitor's download must never depend on SMTP.
- **Once per session.** `Session.report_mailed` guards it, so three clicks are
  one event. Verified by clicking download twice and finding exactly one send in
  the log.

## Verified end to end, not just accepted by SMTP

Ran a live interview, downloaded twice, then read the message back over IMAP:

    SUBJECT : Report taken: The information cannot be found (59%), Phase 1 · Find it
    ATTACHED: readiness-diagnostic-data_not_retrievable-89493c7f.pdf, 41,819 bytes
    PDF ok  : True

## Two things that will confuse the next person

1. **It lands in `Folders/RealTimeData`, not INBOX.** A Sieve rule on the
   account files it there. Travis asked for "my inbox"; this is where it
   actually goes, and changing that means changing the Sieve rule, not the code.
2. **`IMAP SEARCH SUBJECT "Report taken"` returns nothing.** The subject carries
   a middot, so the whole header is RFC 2047 encoded and Bridge searches the raw
   bytes. This produced a five minute false negative during verification. Fetch
   headers and decode rather than trusting SEARCH.

## What this does NOT do

No visitor address is captured at download. The page promises no sign up and
means it, so this is an alert saying somebody took a report and what it said,
not a lead anyone can reply to. The body says so in as many words so it is never
mistaken for one. It becomes contactable only if they go on to the commission
form, which arrives separately with their address on it.

Config lives in `~/.config/readiness-diagnostic/env` (600). The Bridge password
is not copied there; `RDX_SMTP_PASS_FILE` points at the one file on this box
that already holds it, same as the ask service.
