# State 2026-09-05: the ACH diagnosis conversation is live on the homepage

Branch `feat/ach-chat-2026-09-05` (from `feat/catalogue-gap-detector`, which was
what the working tree held). The user unit `readiness-diagnostic` runs whatever
is checked out, so this branch IS production for the conversation until merged.
Design: `docs/DESIGN_ACH_CHAT_2026-09-05.md`.

## What shipped
- `app/chat/`: state, deterministic ACH view (`ach.py`), model calls
  (`llm_calls.py`), nodes with gates and budgeted refine loops (`nodes.py`),
  the StateGraph (`graph.py`), the HTTP surface (`api.py`: `POST /chat/session`,
  `POST /chat/turn` as SSE).
- Topology: ingest -> scope -> Send-fan-out classify -> verify (independent
  second reading of every quoted claim) -> ground_gate (quote must be in the
  message; refine loop for the pending item, budget 2) -> commit -> ach_update ->
  decide (engine controller, budget counted in questions put, not evidence
  held) -> wording gate loop | narration gate loop -> persist.
- `engine/controller.advance` gained an optional `questions_asked` so
  volunteered evidence does not spend the question budget. Nothing else in the
  engine changed.
- Tests: `tests/test_chat.py` (planted scenarios through the conversation,
  grounding, wording, reply and narration gates, model down, budget, purity),
  `tests/test_chat_http.py` (opener, streamed turns, idempotent replay, closed
  door). 86 tests pass.
- Homepage: the box is now "The diagnosis conversation" (realtimedata-site
  main, deployed). Board: eight causes with probabilities and deltas, what
  argues against the leader, what would change the conclusion, what was heard
  with the visitor's own words. Verdict hands off into the enquiry form with
  the existing `?from=diagnostic` mechanism.
- Persistence: `rdx_sessions` and `rdx_answers` as for the form, plus
  `rdx_chat_turns` (registered in `re_catalog`).

## Bug found and fixed on the way
`store._upsert` tested table existence with `db.table_names()`, which LanceDB
now paginates at ten. The RealtimeData tenant has more than ten tables, so
every completed diagnostic (form AND chat) had been failing to store with
"Table 'rdx_sessions' already exists" and the form answered 503. Existence is
now tested by opening the table. `etl/catalog.py` had the same listing call.

## Observed live (local Qwen on the 4090)
- 2 to 4 seconds per turn, a full conversation in 30 to 40 seconds.
- Free text yields several readings per message (three from a two sentence
  opener). The verify step drops the over-readings the classifier alone let
  through (a confident reading of the wrong sentence).
- Narration passes its gate first time in the runs seen; the wording and reply
  gates likewise. Fallbacks were exercised only by the tests.

## Open
- The ask service's ReAct interview (`ask.realtimedata.ai/ask`) still runs but
  nothing on the site calls it now; `/contact` and `/px.gif` there are unchanged.
- The catalogue remains UNVALIDATED (the backtest gate stands).
- Rate limits are the form's; the conversation costs up to eight model calls a
  turn, so `RDX_MAX_CONCURRENCY` (4) is the real ceiling under load.
- Merge to main of this repo, and of the earlier generator branch.

## Later the same evening
- Travis: "we don't need the explanation before we have gathered the right
  information; it seems to be generating results on the first words." The
  ranking, the evidence against the leader and what would change it are now
  emitted only once `min_questions` (6) KNOWN diagnostic readings exist; before
  that the board shows "N of at least 6 readings before any explanation is
  shown" and what was heard. The opener ranks nothing. Verified live: hidden
  after turn 1, first shown after turn 6.
- The retry reading for the pending question now goes through the same quote
  rule and second reading as every other claim. Before, it could force a
  reading of the wrong sentence (the opener about ownership was recorded as
  "information lives in people's heads"). An unanswered question is recorded
  as unknown and the reply moves on without claiming the visitor was unsure.
