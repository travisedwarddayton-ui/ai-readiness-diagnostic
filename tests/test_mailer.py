"""The report email. Composition and posture, not delivery.

Delivery is exercised against the live Bridge separately; these guard the parts
that would be wrong in a way nobody notices: a subject that says nothing, a body
that omits the finding, and the two failure postures.
"""

import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import mailer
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


def test_subject_carries_the_finding():
    """It has to be answerable from a phone lock screen."""
    v, stop = a_verdict()
    subject, _ = mailer._summary(v, reference="abc12345", sector="logistics", stop_reason=stop)
    assert v["primary"]["name"] in subject
    assert "%" in subject
    assert v["roadmap"]["current_name"] in subject


def test_body_repeats_everything_in_the_attachment():
    v, stop = a_verdict()
    _, body = mailer._summary(v, reference="abc12345", sector="logistics", stop_reason=stop)
    assert "abc12345" in body
    assert v["primary"]["name"] in body
    assert v["co_travelling"]["name"] in body
    assert v["roadmap"]["current_name"] in body
    assert "logistics" in body
    for a in v["answers"]:
        assert a["label"] in body, f"{a['evidence_id']} missing from the body"


def test_body_says_there_is_nobody_to_reply_to():
    """No address is captured at download. Saying so stops it being mistaken for
    a contactable lead."""
    v, stop = a_verdict()
    _, body = mailer._summary(v, reference="r", stop_reason=stop)
    assert "No address was captured" in body


def test_body_does_not_disclose_the_method():
    v, stop = a_verdict()
    _, body = mailer._summary(v, reference="r", stop_reason=stop)
    for leak in ("Heuer", "Laney", "Competing Hypotheses", "information gain"):
        assert leak not in body


def test_incomplete_cost_is_labelled_a_floor():
    v, stop = a_verdict()
    v["cost_value"]["complete"] = False
    _, body = mailer._summary(v, reference="r", stop_reason=stop)
    assert "floor" in body


def test_disabled_is_a_status_not_an_exception(monkeypatch):
    """Fail open: the visitor already has their PDF."""
    monkeypatch.setattr(mailer, "settings", replace(mailer.settings, email_enabled=False))
    ok, status = mailer.send_report(b"%PDF-1.4", {}, reference="r")
    assert ok is False and status == "disabled"


def test_a_dead_smtp_path_never_raises(monkeypatch):
    monkeypatch.setattr(mailer, "settings",
                        replace(mailer.settings, email_enabled=True, smtp_port=1))
    v, _ = a_verdict()
    ok, status = mailer.send_report(b"%PDF-1.4", v, reference="r")
    assert ok is False and status.startswith("failed:")
