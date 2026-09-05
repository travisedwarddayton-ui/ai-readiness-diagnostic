"""The model's jobs in the conversation, each a single generate step. Gates
live in nodes.py; nothing here decides anything about the diagnosis.

Every function returns a candidate and never raises LLMUnavailable to the
graph: the caller gets None and applies the authored fallback.
"""
from __future__ import annotations

import json
import logging
from typing import Dict, List, Optional, Sequence

from engine.types import Catalogue, Evidence

from ..elicit import SYSTEM as WORDING_SYSTEM
from ..interpret import SYSTEM as CLASSIFY_SYSTEM, unknown_state
from ..llm import LLMUnavailable, chat

log = logging.getLogger("rdx.chat.llm")

MAX_CANDIDATES = 6

SCOPE_SYSTEM = """You read a person's message and say which of a fixed list of questions it answers.

Rules:
- A question counts only if the message gives a real answer to it, in substance.
- Do not list a question because the topic is nearby. Absence is fine.
- Return JSON only."""


async def scope(message: str, items: Sequence[Evidence], pending: Optional[str]) -> Optional[List[str]]:
    """Which items does the message answer. None when the model is down."""
    ids = [e.id for e in items]
    if not ids:
        return []
    listing = "\n".join(f"- {e.id}: {' '.join(e.prompt.split())}" for e in items)
    schema = {
        "type": "object",
        "properties": {"items": {"type": "array", "items": {"type": "string", "enum": ids}, "maxItems": MAX_CANDIDATES}},
        "required": ["items"],
        "additionalProperties": False,
    }
    user = f"Questions:\n{listing}\n\nMessage:\n{message}"
    if pending:
        user += f"\n\nThe person was just asked: {pending}"
    try:
        raw = await chat([{"role": "system", "content": SCOPE_SYSTEM}, {"role": "user", "content": user}],
                         temperature=0.0, max_tokens=120, json_schema=schema, schema_name="scope")
        data = json.loads(raw)
        return [i for i in data.get("items", []) if i in ids][:MAX_CANDIDATES]
    except (LLMUnavailable, json.JSONDecodeError, TypeError, AttributeError) as e:
        log.warning("scope unavailable: %s", e)
        return None


GROUNDED_SYSTEM = CLASSIFY_SYSTEM + """
- Also return "quote": the exact words from the message that decide your choice, copied verbatim, at most 25 words. If nothing decides it, choose the "do not know" option and return an empty quote."""


async def classify_grounded(item: Evidence, message: str, question_asked: str = "") -> Dict:
    """One item, one state, and the words it rests on. Fails closed to unknown."""
    fallback = {"evidence_id": item.id, "state_id": unknown_state(item), "quote": "", "confident": False, "source": "scope"}
    schema = {
        "type": "object",
        "properties": {
            "state_id": {"type": "string", "enum": [s.id for s in item.states]},
            "quote": {"type": "string", "maxLength": 300},
            "confident": {"type": "boolean"},
        },
        "required": ["state_id", "quote", "confident"],
        "additionalProperties": False,
    }
    # A click on an option arrives as the label itself: no model needed.
    text = (message or "").strip()
    for st in item.states:
        if text == st.id or text.lower() == st.label.lower():
            return {"evidence_id": item.id, "state_id": st.id, "quote": text, "confident": not st.unknown, "source": "scope"}
    options = "\n".join(f"- {s.id}: {s.label}" for s in item.states)
    user = (f"Question:\n{question_asked or ' '.join(item.prompt.split())}\n\n"
            f"Their message:\n{message}\n\nOptions:\n{options}")
    try:
        raw = await chat([{"role": "system", "content": GROUNDED_SYSTEM}, {"role": "user", "content": user}],
                         temperature=0.0, max_tokens=160, json_schema=schema, schema_name="grounded_classification")
        data = json.loads(raw)
        return {"evidence_id": item.id, "state_id": data["state_id"], "quote": data.get("quote", "") or "",
                "confident": bool(data.get("confident", False)), "source": "scope"}
    except (LLMUnavailable, json.JSONDecodeError, TypeError, KeyError) as e:
        log.warning("grounded classify unavailable for %s: %s", item.id, e)
        return fallback


async def word_question(item: Evidence, sector: str, findings: Sequence[str]) -> Optional[str]:
    canonical = " ".join(item.prompt.split())
    context = f"The company works in: {sector}.\n" if sector.strip() else ""
    avoid = ("\nThe previous attempt was rejected because: " + "; ".join(findings) + ". Fix that.") if findings else ""
    user = f"{context}Rewrite this question:\n\n{canonical}{avoid}"
    try:
        out = await chat([{"role": "system", "content": WORDING_SYSTEM}, {"role": "user", "content": user}],
                         temperature=0.3, max_tokens=120)
        return out.strip().strip("\"' ")
    except LLMUnavailable as e:
        log.warning("wording unavailable: %s", e)
        return None


REPLY_SYSTEM = """You are the voice of a short diagnostic conversation with a business owner.

You are given the readings that were just recorded from what they said, and the next question.
Write one or two plain sentences that acknowledge what they told you, using ONLY those readings,
then ask the next question EXACTLY as given, word for word, as the last sentence.

Rules, all hard:
- Never mention causes, hypotheses, diagnoses, scores, probabilities or what an answer implies.
- A reading marked "not answered yet" means the message did not address that question: do not say they were unsure or did not know; simply move on to the next question.
- No numbers unless they appear in the readings.
- No praise, no advice, no promises. Under 80 words in total."""


async def compose_reply(readings: Sequence[str], question_text: str, findings: Sequence[str]) -> Optional[str]:
    recorded = "\n".join(f"- {r}" for r in readings) if readings else "- (nothing new was recorded this turn)"
    avoid = ("\nThe previous attempt was rejected because: " + "; ".join(findings) + ". Fix that.") if findings else ""
    user = f"Readings recorded:\n{recorded}\n\nNext question (verbatim):\n{question_text}{avoid}"
    try:
        return (await chat([{"role": "system", "content": REPLY_SYSTEM}, {"role": "user", "content": user}],
                           temperature=0.3, max_tokens=200)).strip()
    except LLMUnavailable as e:
        log.warning("reply unavailable: %s", e)
        return None


NARRATE_SYSTEM = """You write the conclusion of a diagnostic conversation for the business owner who answered it.

You are given the facts of the result. Use only them. Plain business English, no jargon,
under 170 words, four short paragraphs at most:
1. the most likely cause, in one or two sentences, and the one that tends to travel with it;
2. what argued against that conclusion, so they can judge it themselves;
3. which answers the conclusion rests on and what would change it;
4. the phase they are in and the first move.

Rules, all hard: name no cause that is not in the facts; use no number that is not in the facts;
promise nothing; sell nothing; do not mention this being generated."""


async def narrate(facts: Dict, findings: Sequence[str]) -> Optional[str]:
    avoid = ("\nThe previous attempt was rejected because: " + "; ".join(findings) + ". Fix that.") if findings else ""
    user = "Facts:\n" + json.dumps(facts, ensure_ascii=False, indent=1) + avoid
    try:
        return (await chat([{"role": "system", "content": NARRATE_SYSTEM}, {"role": "user", "content": user}],
                           temperature=0.3, max_tokens=420)).strip()
    except LLMUnavailable as e:
        log.warning("narration unavailable: %s", e)
        return None


VERIFY_SYSTEM = """You check one reading taken from a person's message.

You are given a question, and a quote from the message that was used to answer it.
Say whether the quote genuinely answers THAT question. A quote about a different
matter, however related, does not. Return JSON only."""


async def verify_claim(item: Evidence, quote: str) -> Optional[bool]:
    """Independent second reading, blind to the state chosen. None when the model is down."""
    schema = {"type": "object", "properties": {"answers_question": {"type": "boolean"}},
              "required": ["answers_question"], "additionalProperties": False}
    user = f"Question:\n{' '.join(item.prompt.split())}\n\nQuote from the message:\n{quote}"
    try:
        raw = await chat([{"role": "system", "content": VERIFY_SYSTEM}, {"role": "user", "content": user}],
                         temperature=0.0, max_tokens=30, json_schema=schema, schema_name="verify")
        return bool(json.loads(raw).get("answers_question", False))
    except (LLMUnavailable, json.JSONDecodeError, TypeError, AttributeError) as e:
        log.warning("verify unavailable for %s: %s", item.id, e)
        return None
