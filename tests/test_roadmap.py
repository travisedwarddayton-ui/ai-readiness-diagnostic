"""The roadmap: generic phases, company specific position.

The property that carries the whole sales argument is that position is the
LOWEST phase carrying real mass, not the phase of the most likely cause. A
company can be most likely to have a phase 2 problem and still be in phase 0,
because phase 2 work does not hold without phase 0.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine.catalogue import CatalogueError, load
from engine.controller import advance, verdict
from engine.roadmap import MASS_FLOOR, build
from engine.types import Observation
from tests.scenarios import SCENARIOS, VALUATION

CAT = load(Path(__file__).resolve().parent.parent / "catalogues" / "ai_readiness_v1.yaml")


def run(truth):
    obs = []
    while True:
        step = advance(CAT, obs)
        if step.done:
            return obs, step
        obs.append(Observation(step.evidence.id, truth.get(step.evidence.id, "unknown")))


def road(planted):
    obs, _ = run({**SCENARIOS[planted], **VALUATION})
    return verdict(CAT, obs)["roadmap"]


# ------------------------------------------------------------- the catalogue
def test_every_cause_sits_in_a_real_phase():
    assert CAT.phases, "the catalogue defines no phases"
    for h in CAT.hypotheses:
        assert 0 <= h.phase < len(CAT.phases), f"{h.id} phase {h.phase} out of range"


def test_every_phase_states_what_it_makes_possible_and_when_it_is_done():
    for p in CAT.phases:
        assert p.name and p.becomes_possible and p.exit_condition and p.skipping_costs, p.name


def test_catalogue_rejects_a_cause_pointing_at_a_phase_that_does_not_exist(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text(
        "id: t\nphases:\n  - {name: only one}\n"
        "hypotheses:\n  - {id: a, name: A, phase: 0}\n  - {id: b, name: B, phase: 7}\n"
        "evidence:\n  - id: e\n    prompt: q\n    states:\n"
        "      - id: x\n        lr: {a: 2.0}\n      - {id: y}\n",
        encoding="utf-8",
    )
    with pytest.raises(CatalogueError, match="outside the 1 phases"):
        load(p)


# --------------------------------------------------------------- positioning
@pytest.mark.parametrize("planted", sorted(SCENARIOS))
def test_roadmap_always_renders_every_phase(planted):
    r = road(planted)
    assert len(r["phases"]) == len(CAT.phases)
    assert sum(1 for p in r["phases"] if p["status"] == "current") == 1


@pytest.mark.parametrize("planted", sorted(SCENARIOS))
def test_position_is_the_earliest_live_phase_not_the_likeliest(planted):
    r = road(planted)
    live = [p["index"] for p in r["phases"] if p["causes"]]
    assert r["current_phase"] == min(live), planted


def test_a_minor_early_cause_still_pulls_the_company_back():
    """The argument the product exists to make: a small phase 0 problem beats a
    large phase 4 one, because the later work cannot hold without it."""
    causes = [
        {"id": "late", "name": "Late", "probability": 0.70, "phase": 4, "first_move": ""},
        {"id": "early", "name": "Early", "probability": 0.12, "phase": 0, "first_move": ""},
    ]
    r = build(CAT.phases, causes)
    assert r["current_phase"] == 0
    assert r["furthest_phase"] == 4
    assert r["headline"], "the mismatch has to be said out loud, it is the whole point"


def test_a_cause_below_the_floor_does_not_drag_the_position_back():
    causes = [
        {"id": "late", "name": "Late", "probability": 0.85, "phase": 4, "first_move": ""},
        {"id": "noise", "name": "Noise", "probability": MASS_FLOOR / 2, "phase": 0, "first_move": ""},
    ]
    assert build(CAT.phases, causes)["current_phase"] == 4


def test_no_headline_when_everything_lives_in_one_phase():
    causes = [{"id": "a", "name": "A", "probability": 0.9, "phase": 2, "first_move": ""}]
    r = build(CAT.phases, causes)
    assert r["current_phase"] == 2 and not r["headline"]


def test_a_completely_diffuse_posterior_still_lands_somewhere():
    causes = [{"id": f"h{i}", "name": f"H{i}", "probability": 0.02, "phase": i % 5,
               "first_move": ""} for i in range(8)]
    r = build(CAT.phases, causes)
    assert r["current_phase"] is not None


def test_statuses_are_ordered_consistently():
    r = road("governance_blocks")
    seen = [p["status"] for p in r["phases"]]
    cur = seen.index("current")
    assert all(s == "cleared" for s in seen[:cur])
    assert all(s == "later" for s in seen[cur + 1:])


def test_generic_roadmap_survives_a_company_with_no_causes_in_a_phase():
    """The published roadmap has to read as a roadmap even where this company is
    clean, so every phase carries its full cause list regardless."""
    r = road("no_operating_model")
    assert all(p["all_causes"] for p in r["phases"])
