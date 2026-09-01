"""The forwardable artefact. It is read cold by someone who was not interviewed,
so what matters is that nothing overclaims and nothing is missing."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import report
from engine.catalogue import load
from engine.controller import advance, verdict
from engine.types import Observation
from tests.scenarios import SCENARIOS, VALUATION

CAT = load(Path(__file__).resolve().parent.parent / "catalogues" / "ai_readiness_v1.yaml")


def a_verdict(planted="data_not_retrievable"):
    truth = {**SCENARIOS[planted], **VALUATION}
    obs = []
    while True:
        step = advance(CAT, obs)
        if step.done:
            return verdict(CAT, obs), step.stop_reason
        obs.append(Observation(step.evidence.id, truth.get(step.evidence.id, "unknown")))


def text_of(html: str) -> str:
    return re.sub(r"<[^>]+>", " ", html)


def test_report_renders_a_real_pdf():
    v, stop = a_verdict()
    pdf = report.build_pdf(v, reference="testref1", sector="logistics", stop_reason=stop)
    assert pdf.startswith(b"%PDF"), "not a PDF"
    assert len(pdf) > 8000, "suspiciously small for a four page report"


def test_report_carries_the_roadmap_and_the_arithmetic():
    v, stop = a_verdict()
    t = text_of(report.build_html(v, reference="testref1", stop_reason=stop))
    for phase in CAT.phases:
        assert phase.name in t, f"{phase.name} missing from the report"
    assert "fully loaded hourly cost" in t, "the cost arithmetic is not shown"
    assert "You are here" in t or "Behind you" in t


def test_report_states_that_this_is_a_hypothesis():
    """A document that overclaims is worse than none: the reader who catches it
    discounts everything else on the page."""
    v, stop = a_verdict()
    t = text_of(report.build_html(v, reference="r", stop_reason=stop)).lower()
    assert "hypothesis, not a finding" in t
    assert "least reliable" in t


def test_report_does_not_disclose_the_method():
    """Travis, 2026-09-01: "I don't need to tell other people how to create what
    I created." The disclaimer protects the claim and stays; the recipe is the
    only part that is hard to copy and does not go out."""
    v, _ = a_verdict()
    t = text_of(report.build_html(v, reference="r"))
    for leak in ("Heuer", "Laney", "Competing Hypotheses", "Infonomics",
                 "language model", "information gain"):
        assert leak not in t, f"the report still gives away {leak}"


def test_report_lists_every_answer_given():
    v, _ = a_verdict()
    t = text_of(report.build_html(v, reference="r"))
    for a in v["answers"]:
        assert a["label"] in t, f"answer {a['evidence_id']} not shown"


def test_report_has_no_em_dashes_or_bars():
    """House rule for anything that leaves the building."""
    v, _ = a_verdict()
    t = text_of(report.build_html(v, reference="r"))
    assert "—" not in t and "–" not in t
    assert "|" not in t


def test_report_survives_a_verdict_with_no_cost_inputs():
    v, stop = a_verdict()
    v["cost_value"] = {"currency": "EUR", "total_low": 0, "total_high": 0,
                       "complete": False, "derivation": [], "assumptions": [], "missing": ["salary"]}
    pdf = report.build_pdf(v, reference="r", stop_reason=stop)
    assert pdf.startswith(b"%PDF")
