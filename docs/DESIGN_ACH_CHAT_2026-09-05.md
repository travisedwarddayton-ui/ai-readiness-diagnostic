# Design: the ACH diagnosis conversation

Travis, 2026-09-05: "rebuild the chat llm langgraph to use Analysis of Competing
Hypotheses to help people diagnose their data issues."

## What it is

The homepage question box stops being a requirements interviewer and becomes a
conversation that diagnoses why a company's data and AI are not paying off, by
Heuer's Analysis of Competing Hypotheses, over the same catalogue the form
diagnostic already uses (`catalogues/ai_readiness_v1.yaml`: 8 competing causes,
18 diagnostic items, 4 valuation items, 5 phases).

What the visitor sees, every turn:

1. what the conversation heard, as evidence rows (item, the state it landed on,
   the words of theirs it rests on);
2. the hypothesis board: all eight causes ranked with probabilities, and the
   evidence that argues AGAINST the current leader (Heuer: disprove, do not
   confirm);
3. the next question, chosen because it separates the remaining hypotheses most;
4. at the end: the diagnosis, the co-travelling cause, the answers the
   conclusion rests on, what would change it, the roadmap phase, and the first
   move.

## What does not change

- The engine (`engine/`) is untouched. Posterior, information gain, stop rule,
  sensitivity and verdict are the same functions the form uses. One catalogue,
  one arithmetic, two fronts.
- The model never chooses the question. The controller does, by information
  gain, blind to conversation. ReAct was rejected for this product on 2026-09-01
  because a model that sees the running answer asks questions that confirm it.
- The model has three jobs, each gated and each failing closed to authored
  text: read the visitor's words onto catalogue states, word one question, and
  narrate committed facts.

## Topology (a StateGraph, `app/chat/graph.py`)

```
ingest
  -> scope                 LLM: which unanswered items does this message speak to (enum, max 6)
  -> [Send] classify x N   LLM per item: state + verbatim quote (constrained JSON)
  -> ground_gate           quote must be in the message; unknown never overwrites known
       |-- weak and attempts < 2 --> refine_extract (pending item only) -> ground_gate
  -> commit                observations: one per item, last known wins
  -> ach_update            posterior, matrix, against_leader, would_change
  -> decide                engine.controller.advance
       |-- not done --> word_question -> wording_gate --(weak, <2)--> word_question
       |                 -> compose_reply -> reply_gate --(weak, <2)--> compose_reply
       |                 -> persist -> END
       |-- done -----> conclude -> narrate -> narration_gate --(weak, <2)--> narrate
                         -> persist -> END
```

Fan-out is `langgraph.types.Send` per candidate item. Every LLM stage is
generate -> gate -> budgeted refine -> commit, with the authored fallback as the
commit when the budget runs out.

## State (`app/chat/state.py`)

```python
class Claim(TypedDict):
    evidence_id: str; state_id: str; quote: str; confident: bool; source: str  # scope|refine

class ChatState(TypedDict, total=False):
    session_id: str; turn_seq: int; sector: str; currency: str
    message: str                      # this turn's visitor text, capped
    history: list[dict]               # [{role: visitor|assistant, text, seq}]
    observations: list[dict]          # [{evidence_id, state_id, raw, turn}] one per item
    pending: str | None               # item the last question asked about
    question_asked: str
    candidates: list[str]             # scope output
    claims: list[Claim]               # reducer: operator.add (fan-in)
    grounded: list[Claim]; dropped: list[dict]
    extract_attempt: int
    posterior: dict[str, float]; ranked: list[tuple[str, float]]
    ach: dict                         # matrix, against_leader, would_change
    step: dict                        # done, evidence_id, expected_gain, stop_reason
    question: dict | None             # evidence_id, text, canonical, options
    wording_attempt: int; wording_findings: list[str]
    reply: str; reply_attempt: int; reply_findings: list[str]
    verdict: dict | None
    narration: str; narration_attempt: int; narration_findings: list[str]
    events: list[dict]                # reducer: operator.add; mirrored to SSE
```

`claims` and `events` use `Annotated[list, operator.add]` so fan-in and
per-node emission compose. Everything else is last-write.

## Node contracts

**ingest** reads message, history; writes message (capped at
`settings.max_input_chars`), history (+visitor turn), resets per-turn fields.
Emits nothing.

**scope** reads message, observations, pending, catalogue. Prompt lists the
UNANSWERED diagnostic items (id + canonical prompt) plus the pending item, asks
"which of these does the message answer, if any". Schema
`{"items": [enum of those ids]}`, maxItems 6. Deterministic rules after: the
pending item is always included; the result is capped at 6; on LLMUnavailable
the candidates are `[pending]` or `[]`. Writes candidates.

**classify** (one Send per candidate) reads message, one item. Schema
`{"state_id": enum(item states), "quote": string, "confident": bool}`. Prompt
= interpret.SYSTEM plus "quote the words of theirs that decide it, verbatim".
Writes one Claim into claims. On LLMUnavailable writes the unknown state with an
empty quote and confident false (so the gate drops it).

**ground_gate** reads claims, message, observations, extract_attempt. A claim
survives when: state is not the unknown state, confident is true, and the quote,
whitespace and case folded, is a substring of the message. A surviving claim may
not overwrite a known state with the SAME state (no-op) and an unknown never
overwrites a known one. Writes grounded, dropped (with the reason). Edge: if
pending is set and no grounded claim covers it and extract_attempt < 2 ->
refine_extract; else -> commit.

**refine_extract** reads message, pending, question_asked. Calls the existing
`app.interpret.classify` (single item, fails closed to unknown) and appends its
result as a Claim with source "refine" and quote "" (exempt from the quote rule
because this is the direct answer to the question just asked). Increments
extract_attempt. -> ground_gate.

**commit** merges grounded into observations: dict by evidence_id, last known
state wins, unknown only when the item had nothing. If pending is set and still
uncovered after the loop, records the pending item's unknown state (the form does
the same: not knowing is a finding). Writes observations, emits one `evidence`
event per newly committed observation `{evidence_id, prompt, state_id, label,
quote}`.

**ach_update** deterministic. posterior = engine.inference.update; ranked =
engine.inference.ranked. matrix = for each observation, for each hypothesis: the
LR of the chosen state (>1 consistent, <1 inconsistent, missing neutral).
against_leader = observations whose state has LR < 1 for ranked[0], with the
label and the ratio. would_change = top 3 unasked diagnostic items by
`engine.selection.information_gain` against the current posterior. Emits
`hypotheses` `{ranked: [{id, name, phase, probability, delta}], leader,
against_leader, would_change}`; delta is against the posterior at the previous
turn (carried in the session).

**decide** deterministic: `engine.controller.advance(cat, observations)`. Writes
step. Edge: step.done -> conclude, else -> word_question.

**word_question** reads step.evidence_id, sector, history length,
wording_findings. Blind to posterior and hypotheses by construction (they are
not in its inputs). Uses `app.elicit` wording prompt with the findings from the
last gate appended as "do not: ...". Writes question.text candidate,
wording_attempt += 1.

**wording_gate** rules: non-empty; <= 40 words; one sentence ending in "?"; no
hypothesis name and none of the words cause, diagnosis, hypothesis, likely; the
canonical prompt's key nouns preserved (elicit._acceptable). Weak and attempt <
2 -> word_question with findings; else commit `question.text = canonical`. Emits
`question` `{evidence_id, text, options, expected_gain, asked, budget}`.

**compose_reply** reads the labels of this turn's committed evidence (not the
posterior, not the hypotheses), the question text, and reply_findings. Prompt:
"In one or two sentences acknowledge what they told you using only these
recorded readings, then ask the question verbatim." Writes reply candidate.

**reply_gate** rules: contains question.text verbatim; <= 90 words; no
hypothesis name; every number in the reply appears in the inputs; no promise
words (guarantee, will fix). Weak and attempt < 2 -> compose_reply; else
fallback `"Noted. " + question.text`. Emits `reply` `{text}`.

**conclude** deterministic: verdict = engine.controller.verdict(cat,
observations, currency); adds `ach` (matrix, against_leader, would_change) and
`milestones` = would_change relabelled as "what to watch" (Heuer step 8). Emits
`verdict`.

**narrate** reads verdict fields only: primary {name, summary, first_move,
phase}, co_travelling name, against_leader labels, load_bearing prompts,
cost band if complete, stop_reason. Prompt: write the diagnosis for the person
in <= 180 words, plain English, name only these facts. Writes narration
candidate.

**narration_gate** rules: every hypothesis name in the text is primary or
co_travelling; every number in the text is in the allowed set (probabilities as
whole percentages, cost band ends, questions asked); <= 180 words; mentions the
first move; no URL, no price beyond the cost band. Weak and attempt < 2 ->
narrate with findings; else fallback: authored template from the same fields.
Emits `reply` with the narration.

**persist** on done: `store.persist_verdict` (existing tables, unchanged) with
`channel="chat"` added to the session row (new column, default "form" for old
rows), and the turns to a new table `rdx_chat_turns` {key, session_id, seq,
role, assistant_text, evidence_ids_json, created_at}. The visitor's raw text is
NOT stored, same rule as `rdx_answers`. On every turn (not only done): nothing,
the session store holds the state; a crash loses at most one unfinished free
conversation, which is the existing posture for the form.

## Session and endpoints (`app/main.py`)

`Session` gains `history: list`, `turn_seq: int`, `prev_posterior: dict`,
`channel: str`. Sessions stay server-side in the existing TTL store (2 h).

- `POST /chat/session` body `{sector?, currency?}` -> `{session_id, opener,
  hypotheses: [{id, name, phase, probability}]}` where probabilities are the
  priors. The opener is authored text plus the first question from
  `advance(cat, [])`, worded through the same gate.
- `POST /chat/turn` body `{session_id, message}` -> `text/event-stream`, one
  `data:` line per event in the order the nodes emit them, then `done`
  `{session_id, asked, budget, finished, reference?}`. Events stream live via
  `graph.astream(..., stream_mode="custom")` and `get_stream_writer()`.
- Rate limits and the generation semaphore are the existing ones. Max input
  2,000 chars. A finished session answers 409.

Idempotency: a turn is keyed by `(session_id, turn_seq)`; the client sends
`turn_seq`; a repeat of the last seq returns the last turn's events from the
session without running the graph. Observations are one row per evidence id, so
re-running a turn converges.

## SSE protocol (what the homepage renders)

```
{"type":"evidence","evidence_id","prompt","state_id","label","quote"}
{"type":"hypotheses","ranked":[{id,name,phase,probability,delta}],"leader",
 "against_leader":[{evidence_id,label,ratio}],"would_change":[{evidence_id,prompt,gain}]}
{"type":"question","evidence_id","text","options":[{id,label}],"expected_gain","asked","budget"}
{"type":"reply","text"}
{"type":"verdict", ...verdict}
{"type":"error","message"}
{"type":"done","session_id","asked","budget","finished","reference"}
```

## Failure modes

- Model down: scope -> [pending]; classify -> unknown, dropped; refine ->
  unknown; commit records unknown for pending; controller proceeds; wording and
  reply fall back to canonical and "Noted."; narration falls back to the
  template. The conversation stays coherent with zero model calls succeeding.
- Model invents a quote: dropped by the gate, logged in `dropped`.
- Model answers many items from one message: capped at 6, each gated.
- Visitor corrects an earlier answer: commit replaces the state for that item.
- Visitor asks a question instead of answering: refine yields unknown, the
  controller re-asks nothing (unknown is recorded) and moves on; the reply says
  so plainly.

## Acceptance tests (`tests/test_chat.py`, fake model)

1. Planted scenarios from `tests/scenarios.py` driven through the chat: a
   scripted visitor answers each question with the state's label; the fake
   classifier maps label -> state with the label as quote; the verdict's primary
   equals the planted cause for every scenario the form recovers.
2. Grounding: a claim whose quote is not in the message is dropped; the pending
   item then goes through refine; unknown never overwrites known; a known state
   replaces an earlier known state.
3. Idempotency: the same `(session, turn_seq)` twice yields identical
   observations and no duplicate rows.
4. Wording gate: a rewrite that names a cause falls back to the canonical prompt.
5. Reply gate: a reply missing the question text is rejected and the fallback
   contains the question.
6. Narration gate: a narration with a number outside the allowed set falls back
   to the template.
7. Model down: the whole conversation completes with LLMUnavailable raised on
   every call.
8. Stop rule: a conversation never exceeds `max_questions` questions.
