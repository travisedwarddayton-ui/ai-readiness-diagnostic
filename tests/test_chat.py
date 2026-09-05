"""The conversation, driven by a fake model and a scripted visitor.

The fake model answers each job the way a competent model would from the words
alone: scope by which state labels appear in the message, classification by the
matching label with that label as the quote, wording by echoing the canonical
question, reply and narration by simple assembly. Individual tests then replace
one job with a misbehaving one to prove the gate in front of it.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import interpret  # noqa: E402
from app.chat import llm_calls, nodes  # noqa: E402
from app.chat.graph import conversation  # noqa: E402
from app.graph import catalogue  # noqa: E402
from app.llm import LLMUnavailable  # noqa: E402
from tests.scenarios import SCENARIOS, VALUATION  # noqa: E402

CAT = catalogue()


def _labels_in(message: str):
    """(item, state) pairs whose label appears verbatim in the message."""
    low = message.lower()
    out = []
    for e in CAT.evidence:
        for s in e.states:
            if not s.unknown and s.label.lower() in low:
                out.append((e, s))
                break
    return out


class FakeModel:
    """Dispatches on schema_name / system prompt. Returns strings like the real client."""

    def __init__(self):
        self.calls = []

    async def __call__(self, messages, *, temperature=None, max_tokens=None, json_schema=None, schema_name="result"):
        system = messages[0]["content"]
        user = messages[-1]["content"]
        self.calls.append(schema_name or system[:20])
        if schema_name == "scope":
            msg = user.split("Message:\n", 1)[1].split("\n\nThe person was just asked")[0]
            allowed = json_schema["properties"]["items"]["items"]["enum"]
            return json.dumps({"items": [e.id for e, _ in _labels_in(msg) if e.id in allowed]})
        if schema_name == "grounded_classification":
            msg = user.split("Their message:\n", 1)[1].split("\n\nOptions:")[0]
            enum = json_schema["properties"]["state_id"]["enum"]
            for e, s in _labels_in(msg):
                if s.id in enum:
                    return json.dumps({"state_id": s.id, "quote": s.label, "confident": True})
            return json.dumps({"state_id": enum[-1], "quote": "", "confident": False})
        if schema_name == "verify":
            q = user.split("Quote from the message:\n", 1)[1].strip().lower()
            return json.dumps({"answers_question": any(s.label.lower() == q for e in CAT.evidence for s in e.states)})
        if schema_name == "classification":  # app.interpret.classify (refine path)
            answer = user.split("Their answer:\n", 1)[1].split("\n\nOptions:")[0]
            enum = json_schema["properties"]["state_id"]["enum"]
            for e, s in _labels_in(answer):
                if s.id in enum:
                    return json.dumps({"state_id": s.id, "confident": True})
            return json.dumps({"state_id": enum[-1], "confident": False})
        if "Rewrite this question" in user:
            return user.split("Rewrite this question:\n\n", 1)[1].split("\nThe previous attempt")[0].strip()
        if "Next question (verbatim)" in user:
            q = user.split("Next question (verbatim):\n", 1)[1].split("\nThe previous attempt")[0].strip()
            return "Thank you, that is recorded. " + q
        if user.startswith("Facts:"):
            facts = json.loads(user[len("Facts:\n"):].split("\nThe previous attempt")[0])
            p = facts["most_likely_cause"]
            return f"The most likely cause is {p['name']}. {p['summary']} First move: {p['first_move']}"
        return ""


@pytest.fixture
def fake(monkeypatch):
    fm = FakeModel()
    monkeypatch.setattr(llm_calls, "chat", fm)
    monkeypatch.setattr(interpret, "chat", fm)
    return fm


def _run(state):
    return asyncio.run(conversation.ainvoke(state))


def _session(seq=1):
    return {"session_id": "t", "turn_seq": seq, "sector": "", "currency": "EUR",
            "history": [], "observations": [], "pending": None, "question_asked": "", "prev_posterior": {}}


def _answer_with_label(item_id, state_id):
    return CAT.item(item_id).state(state_id).label


def _converse(scenario: dict, fake, opener="We bought an AI tool last year and nobody can say what it changed."):
    """Scripted visitor: answers every question with the planted state's label."""
    s = _session(1)
    out = _run({**s, "message": opener})
    turns = 1
    while not out.get("finished"):
        q = out.get("question")
        assert q, "no question and not finished"
        planted = scenario.get(q["evidence_id"]) or VALUATION.get(q["evidence_id"])
        reply = _answer_with_label(q["evidence_id"], planted) if planted else "I do not know"
        turns += 1
        out = _run({**out, "message": reply, "turn_seq": turns, "claims": [], "events": []})
        assert turns < 40, "conversation did not terminate"
    return out, turns


@pytest.mark.parametrize("cause", sorted(SCENARIOS))
def test_planted_cause_recovered_through_conversation(cause, fake):
    out, turns = _converse(SCENARIOS[cause], fake)
    v = out["verdict"]
    assert v["primary"]["id"] == cause, (cause, [(c["id"], c["probability"]) for c in v["causes"][:3]])
    assert v["questions_put"] <= CAT.max_questions and v["questions_put"] == turns - 1
    assert out["reply"] and "http" not in out["reply"]
    kinds = [e["type"] for e in out["events"]]
    assert "verdict" in kinds and "hypotheses" in kinds


def test_grounding_drops_invented_quote(fake, monkeypatch):
    async def lying(item, message, question_asked=""):
        return {"evidence_id": item.id, "state_id": item.states[0].id, "quote": "words never said",
                "confident": True, "source": "scope"}
    monkeypatch.setattr(llm_calls, "classify_grounded", lying)
    async def scope_all(message, items, pending):
        return [items[0].id]
    monkeypatch.setattr(llm_calls, "scope", scope_all)
    out = _run({**_session(), "message": "hello there"})
    reasons = {d["why"] for d in out["dropped"] if d.get("source") == "scope"}
    assert reasons and reasons <= {"quote not in message", "quote does not answer the question"}
    assert not [c for c in out["grounded"] if c.get("source") == "scope"]


def test_unknown_never_overwrites_known_and_known_replaces_known(fake):
    s = _session()
    item = CAT.diagnostic[0]
    known = [x for x in item.states if not x.unknown]
    s["observations"] = [{"evidence_id": item.id, "state_id": known[0].id, "raw": "", "turn": 0}]
    # a message that says nothing about it: stays
    out = _run({**s, "message": "nothing relevant here"})
    assert next(o for o in out["observations"] if o["evidence_id"] == item.id)["state_id"] == known[0].id
    # a correction with another known label: replaces
    out2 = _run({**out, "message": f"Actually, {known[1].label}", "turn_seq": 2, "pending": item.id,
                 "question_asked": item.prompt, "claims": [], "events": []})
    assert next(o for o in out2["observations"] if o["evidence_id"] == item.id)["state_id"] == known[1].id
    assert len([o for o in out2["observations"] if o["evidence_id"] == item.id]) == 1


def test_wording_gate_falls_back_when_a_cause_is_named(fake, monkeypatch):
    leak = CAT.hypotheses[0].name
    async def leaky(item, sector, findings):
        return f"Given {leak}, {item.prompt.strip()}"
    monkeypatch.setattr(llm_calls, "word_question", leaky)
    out = _run({**_session(), "message": "hello"})
    q = out["question"]
    assert q["text"] == q["canonical"]
    assert any("names a cause" in f for f in out["wording_findings"])


def test_reply_gate_requires_the_question(fake, monkeypatch):
    async def forgetful(readings, question_text, findings):
        return "Interesting. Tell me more."
    monkeypatch.setattr(llm_calls, "compose_reply", forgetful)
    out = _run({**_session(), "message": "hello"})
    assert out["question"]["text"] in out["reply"]
    assert out["reply_attempt"] == nodes.MAX_ATTEMPTS


def test_narration_gate_rejects_invented_number(fake, monkeypatch):
    async def inventor(facts, findings):
        return f"The most likely cause is {facts['most_likely_cause']['name']}. You lose 250000 euros a year. First move: {facts['most_likely_cause']['first_move']}"
    monkeypatch.setattr(llm_calls, "narrate", inventor)
    out, _ = _converse(SCENARIOS["no_baseline"], fake)
    assert "250000" not in out["reply"]
    assert out["narration_attempt"] == nodes.MAX_ATTEMPTS


def test_model_down_still_completes(monkeypatch):
    async def down(*a, **k):
        raise LLMUnavailable("down")
    monkeypatch.setattr(llm_calls, "chat", down)
    monkeypatch.setattr(interpret, "chat", down)
    s = _session(1)
    out = _run({**s, "message": "We have a problem with our data."})
    turns = 1
    while not out.get("finished"):
        q = out["question"]
        assert q["text"] == q["canonical"]
        turns += 1
        out = _run({**out, "message": "no idea", "turn_seq": turns, "claims": [], "events": []})
        assert turns < 40
    assert out["verdict"]["primary"]
    assert out["reply"]


def test_never_exceeds_question_budget(fake):
    out, _ = _converse({}, fake)  # a visitor who does not know anything
    assert out["verdict"]["questions_put"] <= CAT.max_questions


def test_turn_is_a_pure_function_of_its_inputs(fake):
    s = {**_session(), "message": "We bought a tool before we had a problem."}
    a = _run(dict(s))
    b = _run(dict(s))
    assert a["observations"] == b["observations"]
    assert [e["type"] for e in a["events"]] == [e["type"] for e in b["events"]]


def test_no_explanation_before_enough_readings(fake):
    out = _run({**_session(), "message": "We bought a tool before we had a problem."})
    hy = [e for e in out["events"] if e["type"] == "hypotheses"]
    assert hy and hy[-1]["ready"] is False and hy[-1]["ranked"] == [] and hy[-1]["leader"] is None
    out2, _ = _converse(SCENARIOS["no_baseline"], fake)
    seen_ready = [e for e in out2["events"] if e["type"] == "hypotheses" and e["ready"]]
    assert seen_ready and seen_ready[-1]["readings"] >= CAT.min_questions
