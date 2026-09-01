"""Belief update. Deterministic, auditable, no model involved.

Naive Bayes over competing hypotheses. The conditional independence assumption
is the right first model here rather than a convenient one: the founding
observation is that symptoms travel together *because they share an upstream
cause*, which is precisely marginal correlation with conditional independence
given the cause.

Where it genuinely breaks is a symptom that causes another symptom directly,
without routing through the root cause. Those chains are collapsed into a single
composite evidence item at authoring time rather than corrected here, so that
one fact cannot be counted three times and overstate confidence.
"""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Sequence

from .types import NEUTRAL, Catalogue, Evidence, Observation, Posterior


def conditional(evidence: Evidence, hypothesis_id: str) -> Dict[str, float]:
    """P(E = s | H) for every state s, from the authored likelihood ratios.

    Ratios are relative to a neutral 1.0 and normalised across the states of
    this item, which turns a sparse hand written table into a proper
    distribution without the author having to make the rows sum to one.
    """
    weights = {
        s.id: float(s.lr.get(hypothesis_id, NEUTRAL))
        for s in evidence.states
        if not s.unknown
    }
    total = sum(weights.values())
    if total <= 0:
        n = len(weights) or 1
        return {k: 1.0 / n for k in weights}
    return {k: v / total for k, v in weights.items()}


def prior(catalogue: Catalogue) -> Posterior:
    total = sum(h.prior for h in catalogue.hypotheses)
    if total <= 0:
        n = len(catalogue.hypotheses) or 1
        return {h.id: 1.0 / n for h in catalogue.hypotheses}
    return {h.id: h.prior / total for h in catalogue.hypotheses}


def normalise(scores: Dict[str, float]) -> Posterior:
    total = sum(scores.values())
    if total <= 0:
        n = len(scores) or 1
        return {k: 1.0 / n for k in scores}
    return {k: v / total for k, v in scores.items()}


def update(catalogue: Catalogue, observations: Sequence[Observation]) -> Posterior:
    """Posterior from the prior and the whole observation log.

    A pure function of the log, so re-running converges to the same state and a
    session resumes exactly. Computed in log space because a long interview
    multiplies enough small numbers to underflow otherwise.
    """
    log_p = {hid: math.log(p) if p > 0 else -math.inf for hid, p in prior(catalogue).items()}

    for obs in observations:
        item = catalogue.item(obs.evidence_id)
        if item.kind != "diagnostic":
            continue
        state = item.state(obs.state_id)
        # "I do not know" is recorded but moves nothing. Heuer would insist:
        # absence of an answer is not evidence for any particular hypothesis.
        if state.unknown:
            continue
        for hid in log_p:
            p = conditional(item, hid).get(obs.state_id, 0.0)
            log_p[hid] += math.log(p) if p > 0 else -30.0  # floor, never -inf

    top = max(log_p.values())
    return normalise({hid: math.exp(v - top) for hid, v in log_p.items()})


def entropy(posterior: Posterior) -> float:
    """Shannon entropy in bits. Zero means one hypothesis carries all the mass."""
    return -sum(p * math.log2(p) for p in posterior.values() if p > 0)


def ranked(posterior: Posterior) -> List[tuple]:
    return sorted(posterior.items(), key=lambda kv: kv[1], reverse=True)
