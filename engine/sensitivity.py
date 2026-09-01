"""Heuer step six: how sensitive is the conclusion to a few critical items.

Falls out of the matrix for free once the posterior is a pure function of the
observation log. For each answer given, drop it and recompute: if the ranking
changes, that single answer is load bearing and the report should say so.

This is also the honest half of the deliverable. A diagnosis that rests on one
answer is a weaker claim than one that survives dropping any of them, and
saying which is which is what separates an assessment from a horoscope.
"""

from __future__ import annotations

from typing import Dict, List, Sequence

from .inference import ranked, update
from .types import Catalogue, Observation


def leave_one_out(catalogue: Catalogue, observations: Sequence[Observation]) -> List[Dict]:
    full = update(catalogue, observations)
    top = ranked(full)[0][0] if full else None
    out: List[Dict] = []

    for i, obs in enumerate(observations):
        item = catalogue.item(obs.evidence_id)
        if item.kind != "diagnostic" or item.state(obs.state_id).unknown:
            continue
        without = list(observations[:i]) + list(observations[i + 1:])
        post = update(catalogue, without)
        new_top = ranked(post)[0][0] if post else None
        out.append(
            {
                "evidence_id": obs.evidence_id,
                "state_id": obs.state_id,
                "prompt": item.prompt,
                "shifted_conclusion": new_top != top,
                "top_without": new_top,
                "delta": round(full.get(top, 0.0) - post.get(top, 0.0), 4) if top else 0.0,
            }
        )

    # Most load bearing first: the answers that carried the conclusion.
    return sorted(out, key=lambda d: (not d["shifted_conclusion"], -abs(d["delta"])))


def load_bearing(catalogue: Catalogue, observations: Sequence[Observation]) -> List[Dict]:
    """Only the answers that actually moved the conclusion."""
    return [d for d in leave_one_out(catalogue, observations) if d["shifted_conclusion"]]
