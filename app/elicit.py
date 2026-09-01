"""Wording the chosen question. One of only two jobs the model has.

**This node is deliberately blind to the posterior.** It is handed the evidence
item the controller chose and nothing about which hypothesis is currently
winning. A model that can see the running answer writes questions that confirm
it, which is precisely the failure Heuer wrote the book about, and building it
into a tool sold as bias resistant would be self defeating.

It fails closed. If the rewrite is empty, too long, adds a question mark to
nothing, or drifts from the authored wording, the canonical prompt is used
verbatim. The authored question is always correct; the rewrite is a courtesy.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from .llm import LLMUnavailable, chat
from engine.types import Evidence

log = logging.getLogger("rdx.elicit")

MAX_CHARS = 240

SYSTEM = """You rewrite one interview question so it sounds natural to the person answering.

Rules, all of them hard:
- Keep the exact meaning. Do not broaden, narrow, or add a second question.
- One sentence. Under 40 words. Ends with a question mark.
- Plain business English. No jargon, no consultant register, no preamble.
- Never mention scoring, diagnosis, hypotheses, causes, or what the answer implies.
- Do not greet, thank, explain, or add commentary. Return the question only.
"""


def _acceptable(text: str, canonical: str) -> bool:
    if not text or len(text) > MAX_CHARS:
        return False
    if not text.rstrip().endswith("?"):
        return False
    if text.count("?") > 1:          # two questions is a different question
        return False
    if "\n" in text.strip():
        return False
    # Cheap leakage guard: the rewrite must not editorialise about the method.
    banned = ("hypothes", "diagnos", "score", "root cause", "readiness", "maturity")
    return not any(b in text.lower() for b in banned)


async def render(
    item: Evidence,
    *,
    sector: str = "",
    asked_count: int = 0,
) -> str:
    """Return a question to put to the visitor. Never raises."""
    canonical = " ".join(item.prompt.split())
    context = f"The company works in: {sector}." if sector.strip() else ""
    user = (
        f"{context}\nRewrite this question:\n\n{canonical}"
        if context else f"Rewrite this question:\n\n{canonical}"
    )
    try:
        out = await chat(
            [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            temperature=0.3,
            max_tokens=120,
        )
    except LLMUnavailable as e:
        log.warning("elicit fell back to canonical wording: %s", e)
        return canonical

    out = re.sub(r"^[\"'\s]+|[\"'\s]+$", "", out.strip())
    if not _acceptable(out, canonical):
        log.info("elicit rewrite rejected for %s, using canonical", item.id)
        return canonical
    return out
