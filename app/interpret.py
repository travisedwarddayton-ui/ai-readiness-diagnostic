"""Mapping a free text answer onto one of the item's states. The model's other job.

Constrained decoding makes an out of vocabulary answer impossible: the schema is
an enum of exactly this item's state ids. Anything the model is unsure about
lands on the item's own unknown state, which is recorded and moves the posterior
by nothing at all.

That last point is not a convenience. Not knowing whether you have a data owner
is a finding about the company; it is not evidence for a particular cause, and
letting the model force a read would fabricate evidence.
"""

from __future__ import annotations

import json
import logging
from typing import Optional

from .llm import LLMUnavailable, chat
from engine.types import Evidence

log = logging.getLogger("rdx.interpret")

SYSTEM = """You map a person's answer onto one of a fixed list of options.

Rules:
- Choose the option that best matches what they actually said.
- If they hedged, refused, asked a question back, or said anything that does not
  clearly match one option, choose the "do not know" option. Never guess.
- Judge only what they said. Do not infer from what would be typical.
Return JSON only."""


def unknown_state(item: Evidence) -> str:
    for s in item.states:
        if s.unknown:
            return s.id
    return item.states[-1].id


def _schema(item: Evidence) -> dict:
    return {
        "type": "object",
        "properties": {
            "state_id": {"type": "string", "enum": [s.id for s in item.states]},
            "confident": {"type": "boolean"},
        },
        "required": ["state_id", "confident"],
        "additionalProperties": False,
    }


async def classify(item: Evidence, answer: str, *, question_asked: str = "") -> str:
    """Return one state id for this item. Never raises; fails closed to unknown."""
    fallback = unknown_state(item)
    text = (answer or "").strip()
    if not text:
        return fallback

    # A direct click on an option needs no model at all. Most answers arrive
    # this way from the web page, so the 4090 is only used for typed replies.
    for s in item.states:
        if text == s.id or text.lower() == s.label.lower():
            return s.id

    options = "\n".join(f"- {s.id}: {s.label}" for s in item.states)
    user = (
        f"Question asked:\n{question_asked or item.prompt}\n\n"
        f"Their answer:\n{text}\n\nOptions:\n{options}"
    )
    try:
        raw = await chat(
            [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            temperature=0.0,
            max_tokens=80,
            json_schema=_schema(item),
            schema_name="classification",
        )
        data = json.loads(raw)
    except (LLMUnavailable, json.JSONDecodeError, TypeError) as e:
        log.warning("interpret failed closed to unknown for %s: %s", item.id, e)
        return fallback

    state_id = data.get("state_id")
    if not any(s.id == state_id for s in item.states):
        return fallback
    # An unconfident read is not evidence. Treat it as an abstention.
    if not data.get("confident", False):
        return fallback
    return state_id
