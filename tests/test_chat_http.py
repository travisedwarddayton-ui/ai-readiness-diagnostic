"""The conversation over HTTP with the fake model: opener, streamed turns,
idempotent replay, and the closed door after the verdict."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

import tests.test_chat as T  # noqa: E402
from app import elicit, interpret, store  # noqa: E402
from app.chat import llm_calls  # noqa: E402


@pytest.fixture
def client(monkeypatch):
    fm = T.FakeModel()
    monkeypatch.setattr(llm_calls, "chat", fm)
    monkeypatch.setattr(interpret, "chat", fm)
    monkeypatch.setattr(elicit, "chat", fm)
    monkeypatch.setattr(store, "persist_verdict", lambda **k: "TESTREF1")
    monkeypatch.setattr(store, "persist_chat_turns", lambda **k: None)
    from app.main import app
    return TestClient(app)


def _events(resp):
    return [json.loads(l[6:]) for l in resp.iter_lines() if l.startswith("data: ")]


def test_conversation_over_http(client):
    r = client.post("/chat/session", json={"sector": "hotels"})
    assert r.status_code == 200, r.text
    d = r.json()
    sid, q = d["session_id"], d["question"]
    assert d["opener"].endswith(q["text"]) and d["hypotheses"] == [] and d["needed"] == T.CAT.min_questions

    scenario = T.SCENARIOS["no_decision_owner"]
    seq, finished, done = 0, False, None
    while not finished:
        seq += 1
        planted = scenario.get(q["evidence_id"]) or T.VALUATION.get(q["evidence_id"])
        msg = T.CAT.item(q["evidence_id"]).state(planted).label if planted else "no idea"
        with client.stream("POST", "/chat/turn", json={"session_id": sid, "message": msg, "turn_seq": seq}) as resp:
            assert resp.status_code == 200
            events = _events(resp)
        kinds = [e["type"] for e in events]
        assert kinds[-1] == "done" and "hypotheses" in kinds and "reply" in kinds, kinds
        done = events[-1]
        finished = done["finished"]
        qs = [e for e in events if e["type"] == "question"]
        if qs:
            q = qs[-1]
        assert seq < 40
    assert [e for e in events if e["type"] == "verdict"][0]["primary"]["id"] == "no_decision_owner"

    # the same turn again replays instead of re-running
    with client.stream("POST", "/chat/turn", json={"session_id": sid, "message": "again", "turn_seq": seq}) as resp:
        assert resp.status_code == 200
        assert _events(resp)[-1]["type"] == "done"
    # and the door is closed after the verdict
    assert client.post("/chat/turn", json={"session_id": sid, "message": "more", "turn_seq": seq + 1}).status_code == 409
    # a wrong sequence number is refused
    assert client.post("/chat/turn", json={"session_id": sid, "message": "x", "turn_seq": seq + 5}).status_code == 409


def test_unknown_session_is_404(client):
    assert client.post("/chat/turn", json={"session_id": "nope-nope-nope", "message": "hi", "turn_seq": 1}).status_code == 404
