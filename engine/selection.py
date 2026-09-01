"""Which question to ask next.

This is the part Heuer did not need. Classic ACH is retrospective: the analyst
already holds the evidence and diagnosticity is a bookkeeping property used to
discard the useless. Here evidence is acquired one question at a time against a
finite budget of the client's patience, so diagnosticity becomes the rule for
choosing the next action.

Selection is expected information gain: the reduction in entropy of the
posterior, averaged over the answers we might get. It is deterministic. The
language model never chooses what to ask, only how to word it.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from .inference import conditional, entropy, update
from .types import Catalogue, Evidence, Observation, Posterior


def predictive(catalogue: Catalogue, item: Evidence, posterior: Posterior) -> Dict[str, float]:
    """P(E = s) under the current belief, marginalising over hypotheses."""
    out: Dict[str, float] = {}
    for hid, ph in posterior.items():
        cond = conditional(item, hid)
        for sid, p in cond.items():
            out[sid] = out.get(sid, 0.0) + ph * p
    return out


def information_gain(catalogue: Catalogue, item: Evidence, posterior: Posterior) -> float:
    """Expected bits of entropy removed by asking this question.

    An item whose answers are equally consistent with every hypothesis scores
    zero however dramatic the question sounds. That is the whole point: it is
    what stops the interview asking things that feel probing and settle nothing.
    """
    if item.kind != "diagnostic":
        return 0.0
    before = entropy(posterior)
    marginal = predictive(catalogue, item, posterior)
    after = 0.0
    for sid, p_s in marginal.items():
        if p_s <= 0:
            continue
        # Bayes for this single hypothetical answer.
        scores = {
            hid: ph * conditional(item, hid).get(sid, 0.0)
            for hid, ph in posterior.items()
        }
        total = sum(scores.values())
        if total <= 0:
            continue
        after += p_s * entropy({k: v / total for k, v in scores.items()})
    return max(0.0, before - after)


def rank_candidates(
    catalogue: Catalogue,
    posterior: Posterior,
    asked: Sequence[str],
) -> List[Tuple[Evidence, float]]:
    seen = set(asked)
    scored = [
        (e, information_gain(catalogue, e, posterior))
        for e in catalogue.diagnostic
        if e.id not in seen
    ]
    # Ties break on catalogue order, so the same state always yields the same
    # next question. Determinism is what makes the interview reproducible.
    return sorted(scored, key=lambda t: (-t[1], catalogue.evidence.index(t[0])))


def next_question(
    catalogue: Catalogue,
    posterior: Posterior,
    asked: Sequence[str],
) -> Optional[Tuple[Evidence, float]]:
    candidates = rank_candidates(catalogue, posterior, asked)
    return candidates[0] if candidates else None
