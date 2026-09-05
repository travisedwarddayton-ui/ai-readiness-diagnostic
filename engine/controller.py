"""The deterministic controller: what happens next, and when to stop.

Nothing here consults a language model. Question selection, belief update,
stopping and ranking are arithmetic, so the same answers always produce the same
interview and the same verdict. The model's only jobs, elsewhere, are wording
the chosen question and mapping a free text reply onto one of its states.

The elicitation layer is deliberately never shown the posterior. A model that
can see which hypothesis is winning writes questions that confirm it, which is
the exact failure Heuer wrote the book about.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import cvi as cvi_model
from . import roadmap as roadmap_model
from .inference import entropy, ranked, update
from .selection import information_gain, next_question
from .sensitivity import leave_one_out
from .types import Catalogue, Evidence, Observation, Posterior


@dataclass(frozen=True)
class Step:
    """Either the next question, or the verdict. Never both."""

    done: bool
    posterior: Posterior
    asked: int
    evidence: Optional[Evidence] = None
    expected_gain: float = 0.0
    stop_reason: str = ""


def _valuation_slots(catalogue: Catalogue, observations: Sequence[Observation]) -> Dict:
    """Banded valuation answers, keyed by slot. State ids encode the band as
    'low_high' so the catalogue stays declarative and the parser stays trivial."""
    slots: Dict[str, Optional[Tuple[float, float]]] = {}
    for obs in observations:
        item = catalogue.item(obs.evidence_id)
        if item.kind != "valuation" or not item.valuation_slot:
            continue
        state = item.state(obs.state_id)
        if state.unknown:
            continue
        try:
            low, high = (float(x) for x in state.id.split("_", 1))
        except ValueError:
            continue
        slots[item.valuation_slot] = (low, high)
    return slots


def advance(catalogue: Catalogue, observations: Sequence[Observation],
            *, questions_asked: Optional[int] = None) -> Step:
    """Decide whether to ask again, and if so what.

    `questions_asked` lets a conversational front count the questions it put to
    the visitor rather than the observations it holds: evidence volunteered in
    free text must not spend the question budget."""
    posterior = update(catalogue, observations)
    diagnostic_asked = [
        o.evidence_id for o in observations
        if catalogue.item(o.evidence_id).kind == "diagnostic"
    ]
    asked_all = [o.evidence_id for o in observations]
    n = len(asked_all) if questions_asked is None else questions_asked

    # Valuation items are asked once the diagnosis has settled, so that a
    # question spent on cost is never a question stolen from the diagnosis.
    def _pending_valuation() -> Optional[Evidence]:
        for e in catalogue.valuation:
            if e.id not in asked_all:
                return e
        return None

    top = ranked(posterior)
    confident = bool(top) and top[0][1] >= catalogue.confidence_stop
    at_budget = n >= catalogue.max_questions

    candidate = next_question(catalogue, posterior, diagnostic_asked)
    exhausted = candidate is None
    gain = candidate[1] if candidate else 0.0
    uninformative = candidate is not None and gain < catalogue.min_information_gain

    diagnosis_done = (
        exhausted
        or (len(diagnostic_asked) >= catalogue.min_questions and (confident or uninformative))
    )

    if diagnosis_done and not at_budget:
        pending = _pending_valuation()
        if pending is not None:
            return Step(
                done=False,
                posterior=posterior,
                asked=n,
                evidence=pending,
                expected_gain=0.0,
                stop_reason="",
            )

    if at_budget or (diagnosis_done and _pending_valuation() is None):
        reason = (
            "question budget reached" if at_budget
            else "no question left that would change the answer" if (exhausted or uninformative)
            else "one cause reached the confidence threshold"
        )
        return Step(done=True, posterior=posterior, asked=n, stop_reason=reason)

    if diagnosis_done:
        # Budget remains but diagnosis settled and valuation done: stop.
        return Step(done=True, posterior=posterior, asked=n, stop_reason="diagnosis settled")

    return Step(
        done=False,
        posterior=posterior,
        asked=n,
        evidence=candidate[0],
        expected_gain=gain,
    )


def verdict(catalogue: Catalogue, observations: Sequence[Observation], *, currency: str = "EUR") -> Dict:
    """The full result: ranked causes, the quadrant map, what carried the
    conclusion, and what the symptoms are costing."""
    posterior = update(catalogue, observations)
    order = ranked(posterior)

    causes = []
    for hid, p in order:
        h = catalogue.hypothesis(hid)
        causes.append(
            {
                "id": h.id,
                "name": h.name,
                "summary": h.summary,
                "probability": round(p, 4),
                "layer": h.layer,
                "domain": h.domain,
                "consequence": h.consequence,
                "first_move": h.first_move,
                "phase": h.phase,
            }
        )

    cost = cvi_model.compute(_valuation_slots(catalogue, observations), currency=currency)
    sens = leave_one_out(catalogue, observations)

    return {
        "catalogue": {"id": catalogue.id, "version": catalogue.version, "title": catalogue.title},
        "questions_asked": len(observations),
        "entropy_bits": round(entropy(posterior), 3),
        "primary": causes[0] if causes else None,
        # Real companies have two or three things wrong. A normalised posterior
        # hands you one winner with false confidence, so the report always names
        # the co-travelling second.
        "co_travelling": causes[1] if len(causes) > 1 else None,
        "causes": causes,
        "load_bearing": [d for d in sens if d["shifted_conclusion"]],
        "sensitivity": sens,
        "cost_value": cost.as_dict(),
        "roadmap": roadmap_model.build(catalogue.phases, causes),
        "answers": [
            {
                "evidence_id": o.evidence_id,
                "prompt": catalogue.item(o.evidence_id).prompt,
                "state_id": o.state_id,
                "label": catalogue.item(o.evidence_id).state(o.state_id).label,
            }
            for o in observations
        ],
    }
