# ai-readiness-diagnostic

A free ACH driven diagnostic expert system that names why a company's AI is not
paying off, prices what the problem is costing, and converts into a paid
assessment.

Nothing is built yet. This repo currently holds the business case only.

    python3 build_business_case.py     # rebuilds docs/*.html and the PDF

`build_business_case.py` is the single source of truth. Every number in the PDF
is computed there so it can be reconstructed in a room without the document.

## Three frameworks, three jobs

| Source | Role | Licence |
|---|---|---|
| Heuer, *Psychology of Intelligence Analysis* (CSI 1999) | the inference method (ACH) | US Government work, free to quote |
| DAMA DMBOK | vocabulary of causes | copyrighted, cite only |
| Laney, *Infonomics* (Routledge 2018) | valuation of consequences | copyrighted, model names citable |

## Status

See `docs/STATE_20260901.md`. The immediate next step is not code.
