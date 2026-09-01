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
