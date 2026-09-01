"""Invariants of the deterministic core. No model is involved in any of these."""

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine.catalogue import CatalogueError, load
from engine.controller import advance, verdict
from engine.inference import entropy, prior, ranked, update
from engine.selection import information_gain, next_question
from engine.types import Observation
from tests.scenarios import SCENARIOS, VALUATION

CAT = load(Path(__file__).resolve().parent.parent / "catalogues" / "ai_readiness_v1.yaml")


def run(truth: dict):
    obs = []
    while True:
        step = advance(CAT, obs)
        if step.done:
            return obs, step
        obs.append(Observation(step.evidence.id, truth.get(step.evidence.id, "unknown")))


# ---------------------------------------------------------------- idempotency
def test_posterior_is_a_pure_function_of_the_log():
    obs, _ = run({**SCENARIOS["governance_blocks"], **VALUATION})
    assert update(CAT, obs) == update(CAT, obs)
    # Replaying a prefix and continuing lands in the same place as one pass.
    assert update(CAT, obs) == update(CAT, list(obs))


def test_interview_is_reproducible():
    truth = {**SCENARIOS["data_not_retrievable"], **VALUATION}
    a, _ = run(truth)
    b, _ = run(truth)
    assert [o.evidence_id for o in a] == [o.evidence_id for o in b]


def test_order_of_observations_does_not_change_the_posterior():
    obs, _ = run({**SCENARIOS["no_operating_model"], **VALUATION})
    assert update(CAT, obs) == pytest.approx(update(CAT, list(reversed(obs))), abs=1e-12)


# ------------------------------------------------------------------- abstention
def test_unknown_moves_nothing():
    """Not knowing is a finding about the company, never evidence for a cause."""
    base = prior(CAT)
    unknowns = [
        Observation(e.id, next(s.id for s in e.states if s.unknown))
        for e in CAT.diagnostic
    ]
    assert update(CAT, unknowns) == pytest.approx(base, abs=1e-12)


def test_every_diagnostic_item_offers_an_abstention():
    for e in CAT.diagnostic:
        assert any(s.unknown for s in e.states), f"{e.id} has no unknown state"


# ----------------------------------------------------------------- diagnosticity
def test_selection_prefers_the_most_discriminating_question():
    post = prior(CAT)
    chosen, gain = next_question(CAT, post, [])
    best = max(information_gain(CAT, e, post) for e in CAT.diagnostic)
    assert gain == pytest.approx(best)


def test_information_gain_is_never_negative():
    post = prior(CAT)
    assert all(information_gain(CAT, e, post) >= 0 for e in CAT.evidence)


def test_valuation_items_carry_no_diagnostic_weight():
    post = prior(CAT)
    assert all(information_gain(CAT, e, post) == 0.0 for e in CAT.valuation)
    val = [Observation(e.id, e.states[0].id) for e in CAT.valuation]
    assert update(CAT, val) == pytest.approx(prior(CAT), abs=1e-12)


def test_answers_reduce_uncertainty():
    obs, _ = run({**SCENARIOS["definitions_disagree"], **VALUATION})
    assert entropy(update(CAT, obs)) < entropy(prior(CAT))


# ------------------------------------------------------------------- stopping
def test_never_exceeds_the_question_budget():
    for name, truth in SCENARIOS.items():
        obs, step = run({**truth, **VALUATION})
        assert len(obs) <= CAT.max_questions, name
        assert step.stop_reason


def test_valuation_is_asked_after_the_diagnosis_settles():
    obs, _ = run({**SCENARIOS["no_decision_owner"], **VALUATION})
    kinds = [CAT.item(o.evidence_id).kind for o in obs]
    assert "valuation" in kinds
    first_val = kinds.index("valuation")
    assert "diagnostic" not in kinds[first_val:], "a diagnostic question came after valuation"


# ------------------------------------------------------------------- recovery
@pytest.mark.parametrize("planted", sorted(SCENARIOS))
def test_planted_cause_is_recovered(planted):
    obs, _ = run({**SCENARIOS[planted], **VALUATION})
    assert verdict(CAT, obs)["primary"]["id"] == planted


def test_verdict_always_names_a_co_travelling_cause():
    """Real companies have two or three things wrong; one winner is false
    confidence."""
    obs, _ = run({**SCENARIOS["process_not_instrumented"], **VALUATION})
    v = verdict(CAT, obs)
    assert v["co_travelling"] and v["co_travelling"]["id"] != v["primary"]["id"]


# ----------------------------------------------------------------- catalogue
def test_catalogue_rejects_a_boolean_id(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text(
        "id: t\nhypotheses:\n"
        "  - {id: a, name: A}\n  - {id: b, name: B}\n"
        "evidence:\n  - id: e\n    prompt: q\n    states:\n"
        "      - id: no\n        lr: {a: 2.0}\n      - id: other\n",
        encoding="utf-8",
    )
    with pytest.raises(CatalogueError, match="boolean"):
        load(p)


def test_catalogue_rejects_an_item_that_discriminates_nothing(tmp_path):
    """Heuer step four, enforced at load rather than debugged at interview time."""
    p = tmp_path / "c.yaml"
    p.write_text(
        "id: t\nhypotheses:\n"
        "  - {id: a, name: A}\n  - {id: b, name: B}\n"
        "evidence:\n  - id: e\n    prompt: q\n    states:\n"
        "      - {id: x}\n      - {id: y}\n",
        encoding="utf-8",
    )
    with pytest.raises(CatalogueError, match="discriminates nothing"):
        load(p)


def test_catalogue_rejects_an_unknown_hypothesis_reference(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text(
        "id: t\nhypotheses:\n"
        "  - {id: a, name: A}\n  - {id: b, name: B}\n"
        "evidence:\n  - id: e\n    prompt: q\n    states:\n"
        "      - id: x\n        lr: {ghost: 2.0}\n      - {id: y}\n",
        encoding="utf-8",
    )
    with pytest.raises(CatalogueError, match="unknown hypothesis"):
        load(p)


def test_shipped_catalogue_has_no_extreme_likelihoods():
    """Naive Bayes overcounts correlated evidence, so extreme cells manufacture
    confidence the interview has not earned."""
    for e in CAT.evidence:
        for s in e.states:
            for hid, lr in s.lr.items():
                assert 0.2 <= lr <= 5.0, f"{e.id}.{s.id}.{hid} = {lr}"
