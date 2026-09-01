"""The interview as a LangGraph, imperative style.

One HTTP turn runs one pass of this graph. The session's whole state is its
observation log, so the graph carries nothing between turns: replaying the same
log reproduces the same interview exactly, and a session resumes from any point
without a checkpointer.

Decomposition is real rather than decorative. Two tasks call the model and can
fail independently without taking the turn down (both fail closed). Everything
between them is arithmetic:

    interpret (model)  ->  advance (deterministic)  ->  elicit (model)
                                    |
                                    +->  verdict (deterministic)

The model never decides what happens next. It words the question the controller
chose, and reads the answer back onto a fixed set of states.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from langgraph.func import entrypoint, task

from . import elicit as elicit_mod
from . import interpret as interpret_mod
from .config import settings
from engine.catalogue import load
from engine.controller import advance, verdict
from engine.types import Catalogue, Observation

log = logging.getLogger("rdx.graph")

_catalogue: Optional[Catalogue] = None


def catalogue() -> Catalogue:
    """Loaded once. A bad catalogue fails at startup, never mid interview."""
    global _catalogue
    if _catalogue is None:
        _catalogue = load(settings.catalogue_path)
    return _catalogue


@task
async def interpret_answer(evidence_id: str, answer: str, question_asked: str) -> str:
    item = catalogue().item(evidence_id)
    return await interpret_mod.classify(item, answer, question_asked=question_asked)


@task
async def word_question(evidence_id: str, sector: str, asked_count: int) -> str:
    item = catalogue().item(evidence_id)
    return await elicit_mod.render(item, sector=sector, asked_count=asked_count)


def _restore(log_rows: List[Dict]) -> List[Observation]:
    return [Observation(r["evidence_id"], r["state_id"], r.get("raw", "")) for r in log_rows]


@entrypoint()
async def turn(payload: Dict) -> Dict:
    """One exchange.

    payload:
      observations   the log so far, as dicts
      pending        evidence_id the visitor is answering, or None to open
      answer         their reply (a state id from a click, or free text)
      question_asked the wording they saw, for the interpreter's context
      sector         optional company context for wording only
      currency       label for the cost band; nothing is ever converted
    """
    cat = catalogue()
    observations = _restore(payload.get("observations") or [])
    pending = payload.get("pending")
    answer = (payload.get("answer") or "")[: settings.max_input_chars]
    sector = (payload.get("sector") or "")[:120]

    if pending:
        try:
            cat.item(pending)
        except KeyError:
            return {"error": "unknown question", "observations": payload.get("observations") or []}
        state_id = await interpret_answer(pending, answer, payload.get("question_asked", ""))
        observations = observations + [Observation(pending, state_id, answer)]

    step = advance(cat, observations)
    out_log = [
        {"evidence_id": o.evidence_id, "state_id": o.state_id, "raw": o.raw}
        for o in observations
    ]

    if step.done:
        return {
            "done": True,
            "observations": out_log,
            "stop_reason": step.stop_reason,
            "verdict": verdict(cat, observations, currency=payload.get("currency", "EUR")),
        }

    item = step.evidence
    text = await word_question(item.id, sector, step.asked)
    return {
        "done": False,
        "observations": out_log,
        "asked": step.asked,
        "budget": cat.max_questions,
        # Expected information gain is returned so the interview can show its
        # own reasoning: this is the question that separates the answers most.
        "expected_gain": round(step.expected_gain, 4),
        "question": {
            "evidence_id": item.id,
            "kind": item.kind,
            "text": text,
            "canonical": " ".join(item.prompt.split()),
            "options": [{"id": s.id, "label": s.label} for s in item.states],
        },
    }
