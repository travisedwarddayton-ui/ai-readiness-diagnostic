# The data roadmap on realtimedata.ai, researched 7 September 2026

What the published roadmap is, where every word of it comes from, what was
verified live, and what the phone sized PDF built from it contains.

## Where it lives

| Thing | Location |
| --- | --- |
| Public index | https://realtimedata.ai/roadmap |
| Phase pages | /roadmap/own-it, /roadmap/find-it, /roadmap/agree-it, /roadmap/trace-it, /roadmap/ship-it |
| Source of truth | `catalogues/ai_readiness_v1.yaml`, `phases:` block (v1.0.0) |
| Page generator | `scripts/build_roadmap_pages.py` (writes into `realtimedata-site/public/roadmap/`) |
| Position rule | `engine/roadmap.py` |
| Phone PDF | `scripts/build_roadmap_pdf.py`, output `docs/the-data-roadmap-mobile.pdf` |
| Teaching draft | `docs/ROADMAP_COURSE_TRANSCRIPT.md` (phases 0 and 1 only) |

All six pages returned 200 on 7 September. The working copy in
`realtimedata-site/public/` is byte identical to what the site serves.

## What the roadmap says

Five phases, totally ordered, given away free. The order is a property of the
domain, not of any company, which is why it can be published; what cannot be
copied is knowing which phase a company is in, and that is what the diagnostic
sells.

| Phase | Becomes possible | Artefact when done |
| --- | --- | --- |
| 0 Own it | Progress becomes measurable | One page, four lines |
| 1 Find it | Work can start without an archaeology expedition | An inventory |
| 2 Agree it | Numbers stop being negotiable | Three definitions |
| 3 Trace it | The real process, exceptions included, leaves a record | A month of the real process |
| 4 Ship it | It reaches production and stays there | Four pages and a second pair of hands |

Every phase carries the same six elements, all authored in the catalogue:
three "you are here if" signals, the artefact (with a "not this" and, for
phase 0, a principle), the exit condition, what skipping it costs, four moves
each with a "done when", and the usual mistake. Two phases carry a verified
quotation (Willink and Babin on phase 0, Conway 1968 on phase 1; the Conway
paper is linkable, the book is deliberately not).

That is 5 phases, 20 moves, 5 artefacts, 15 signals, 8 root causes.

**The rule that produces the sales sentence:** a company's position is the
earliest phase still carrying real probability mass (floor 0.10 in
`engine/roadmap.py`), not the phase of its likeliest cause. A phase 0 gap at
twelve percent outranks a phase 4 gap at seventy. The homepage FAQ, the index
page and the report all state it the same way.

## The eight root causes, by phase

| Phase | Cause | Prior |
| --- | --- | --- |
| 0 | No decision owner | 1.3 |
| 0 | No baseline to improve on | 1.2 |
| 0 | The tool arrived before the problem | 1.0 |
| 1 | The information cannot be found | 1.2 |
| 2 | Systems disagree about the same thing | 1.0 |
| 3 | The work leaves no trace | 1.0 |
| 4 | It cannot get approved | 0.9 |
| 4 | Nobody can keep it running | 0.9 |

Eighteen diagnostic questions and four valuation questions discriminate them.
Calibration status is still UNVALIDATED (catalogue header): the backtest
against Beta, InVivo, PFG, CAO, eLearnAfrica and Molist has not been run, so
the priors are authored judgement.

## How the site frames it

- Homepage announcement bar and free block send visitors to the diagnostic
  ("Find my phase, free"); the roadmap card promises "one page per phase" with
  the three signals, the four moves and what skipping costs. All true of the
  generated pages.
- Page form was taken from acquisition.com/training: one page per stage, a
  persistent rail with the whole ladder, a self identification cue per stage,
  one repeated call to action, a resources block. Skin is the Microsoft house
  style (Selawik, radius 0, four squares).
- No prices anywhere, by decision of 2026-09-01.

## Drift found

The deployed index page title and og:title read "Data roadmap: five phases
before AI pays off · Realtime Data". The generator wrote "The data roadmap ·
Realtime Data". The SEO pass of 2026-09-05 edited the generated file by hand,
so the next regeneration would have reverted the title. Fixed in this branch
by carrying the deployed title in `build_roadmap_pages.py`. The five phase
pages are identical to generator output apart from the three installers
(beacon, floating buttons, Google tag).

## The phone PDF

`scripts/build_roadmap_pdf.py` reads the same catalogue and writes
`docs/the-data-roadmap-mobile.pdf`:

- Page 100 x 178 mm (phone proportions), one column, body 11.5 pt so a line
  holds about forty characters, the same measure a phone browser gives at
  sixteen pixels. A viewer fitting the page to the screen shows it at reading
  size with no zoom.
- 36 pages: cover, the ladder, why the order matters, five phases (each opens
  on its own page with a progress strip, signals, artefact, exit condition,
  cost of skipping, the four moves, the usual mistake and the causes that live
  there), the eight ways it fails, and how to find your phase with the
  diagnostic link and contact rows.
- PDF outline carries every phase, every move and every cause, so a phone
  viewer's contents panel is a table of contents. Links are tappable.
- The copy rule (no em dashes, no vertical bars) is enforced by the script,
  which refuses to write if one is found in the visible text.
- Prose that is not in the catalogue is copied from the site generator, so the
  PDF says what the site says.

Regenerate with `.venv/bin/python scripts/build_roadmap_pdf.py`; a catalogue
edit reaches the site, the report and the PDF from one file.

## Still open, not touched here

- The backtest gate before the diagnostic is put in front of a prospect.
- The PDF is not served from the site. If it should be, the natural home is
  `/roadmap/the-data-roadmap.pdf` with a link from the index page's resources
  block, which needs a site branch and a deploy.
