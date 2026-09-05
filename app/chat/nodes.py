"""Nodes of the conversation graph. Deterministic nodes decide; model nodes
propose; gate nodes judge and send weak work back within a budget.

Every gate fails closed to authored text, so the conversation is coherent with
the model down, and a model that leaks the running diagnosis into a question or
invents a number in the conclusion is caught before the visitor sees it.
"""
from __future__ import annotations

import logging
import re
from typing import Dict, List, Optional, Sequence

from langgraph.config import get_stream_writer
from langgraph.types import Send

from engine.controller import advance, verdict as engine_verdict
from engine.types import Catalogue

from ..config import settings
from ..elicit import _acceptable as wording_acceptable
from ..graph import catalogue as load_catalogue
from ..interpret import classify as classify_single, unknown_state
from . import llm_calls
from .ach import observations_from, view
from .state import ChatState, Claim

log = logging.getLogger("rdx.chat")

MAX_ATTEMPTS = 2
REPLY_MAX_WORDS = 90
NARRATION_MAX_WORDS = 190
LEAK_WORDS = ("hypothes", "diagnos", "root cause", "score", "probab", "readiness", "maturity")


def _emit(state: ChatState, event: Dict) -> Dict:
    """Stream the event now and record it for idempotent replay."""
    try:
        get_stream_writer()(event)
    except Exception:  # not inside a streaming run (tests, ainvoke)
        pass
    return {"events": [event]}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def _words(s: str) -> int:
    return len((s or "").split())


def _cat() -> Catalogue:
    return load_catalogue()


# ----------------------------------------------------------------------- ingest
def ingest(state: ChatState) -> Dict:
    msg = (state.get("message") or "").strip()[: settings.max_input_chars]
    history = list(state.get("history") or [])
    history.append({"role": "visitor", "text": msg, "seq": state.get("turn_seq", 0)})
    return {
        "message": msg, "history": history,
        "candidates": [], "claims": [], "grounded": [], "dropped": [], "extract_attempt": 0,
        "committed_now": [], "question": None, "wording_candidate": "", "wording_attempt": 0,
        "wording_findings": [], "reply": "", "reply_candidate": "", "reply_attempt": 0,
        "reply_findings": [], "verdict": None, "narration_candidate": "", "narration_attempt": 0,
        "narration_findings": [], "events": [], "finished": False,
    }


# ------------------------------------------------------------------------ scope
async def scope(state: ChatState) -> Dict:
    cat = _cat()
    answered = {o["evidence_id"] for o in state.get("observations") or []}
    pending = state.get("pending")
    open_items = [e for e in cat.diagnostic if e.id not in answered or e.id == pending]
    if not state.get("message"):
        return {"candidates": [pending] if pending else []}
    found = await llm_calls.scope(state["message"], open_items, pending)
    if found is None:
        found = []
    if pending and pending not in found:
        found = [pending] + found
    return {"candidates": found[: llm_calls.MAX_CANDIDATES]}


def fan_out(state: ChatState):
    """One classification per candidate item, in parallel."""
    cands = state.get("candidates") or []
    if not cands:
        return "verify"
    return [Send("classify", {"message": state["message"], "evidence_id": c,
                              "question_asked": state.get("question_asked", "") if c == state.get("pending") else ""})
            for c in cands]


async def classify(payload: Dict) -> Dict:
    cat = _cat()
    item = cat.item(payload["evidence_id"])
    claim = await llm_calls.classify_grounded(item, payload["message"], payload.get("question_asked", ""))
    return {"claims": [claim]}


# ----------------------------------------------------------------------- verify
async def verify(state: ChatState) -> Dict:
    """Second, independent reading of every quoted claim: does the quote answer
    the question at all. Heuer's discipline applied to the reader itself: a
    confident reading of the wrong sentence is manufactured evidence."""
    cat = _cat()
    out: List[Claim] = []
    for c in state.get("claims") or []:
        if c.get("source") != "scope" or not c.get("quote") or not c.get("confident"):
            out.append(c)
            continue
        item = cat.item(c["evidence_id"])
        if c["state_id"] == unknown_state(item) or _norm(c["quote"]) == _norm(item.state(c["state_id"]).label):
            out.append(c)          # option clicks verify themselves
            continue
        ok = await llm_calls.verify_claim(item, c["quote"])
        if ok is False:
            out.append({**c, "confident": False, "why": "quote does not answer the question"})
        else:
            out.append(c)
    return {"claims_verified": out}


# ------------------------------------------------------------------ ground gate
def ground_gate(state: ChatState) -> Dict:
    cat = _cat()
    msg = _norm(state.get("message"))
    known = {o["evidence_id"]: o["state_id"] for o in state.get("observations") or []}
    grounded: List[Claim] = []
    dropped: List[Dict] = []
    seen = set()
    verified = state.get("claims_verified") or []
    seen_ids = {(c["evidence_id"], c.get("source")) for c in verified}
    # refine claims arrive after verification and join the verified list untouched
    pool = verified + [c for c in (state.get("claims") or []) if (c["evidence_id"], c.get("source")) not in seen_ids and c.get("source") == "refine"]
    for c in pool:
        item = cat.item(c["evidence_id"])
        unk = unknown_state(item)
        if c["evidence_id"] in seen:
            continue
        if c["state_id"] == unk:
            dropped.append({**c, "why": "unknown"})
            continue
        if not c.get("confident"):
            dropped.append({**c, "why": c.get("why") or "not confident"})
            continue
        if c.get("source") != "refine" and _norm(c.get("quote")) not in msg:
            dropped.append({**c, "why": "quote not in message"})
            continue
        if known.get(c["evidence_id"]) == c["state_id"]:
            dropped.append({**c, "why": "already recorded"})
            continue
        seen.add(c["evidence_id"])
        grounded.append(c)
    return {"grounded": grounded, "dropped": dropped}


def after_ground(state: ChatState) -> str:
    pending = state.get("pending")
    covered = {c["evidence_id"] for c in state.get("grounded") or []}
    already = {o["evidence_id"] for o in state.get("observations") or []}
    if pending and pending not in covered and pending not in already and state.get("extract_attempt", 0) < MAX_ATTEMPTS:
        return "refine_extract"
    return "commit"


async def refine_extract(state: ChatState) -> Dict:
    """The direct answer to the question just asked, through the single item
    classifier. Exempt from the quote rule: the question names the item."""
    cat = _cat()
    item = cat.item(state["pending"])
    state_id = await classify_single(item, state.get("message", ""), question_asked=state.get("question_asked", ""))
    claim: Claim = {"evidence_id": item.id, "state_id": state_id, "quote": "",
                    "confident": state_id != unknown_state(item), "source": "refine"}
    return {"claims": [claim], "extract_attempt": state.get("extract_attempt", 0) + 1}


# ----------------------------------------------------------------------- commit
def commit(state: ChatState) -> Dict:
    cat = _cat()
    rows = {o["evidence_id"]: dict(o) for o in state.get("observations") or []}
    committed: List[Dict] = []
    turn = state.get("turn_seq", 0)
    for c in state.get("grounded") or []:
        rows[c["evidence_id"]] = {"evidence_id": c["evidence_id"], "state_id": c["state_id"],
                                  "raw": c.get("quote", ""), "turn": turn}
        committed.append(rows[c["evidence_id"]] | {"quote": c.get("quote", "")})
    pending = state.get("pending")
    if pending and pending not in rows:
        item = cat.item(pending)
        rows[pending] = {"evidence_id": pending, "state_id": unknown_state(item), "raw": "", "turn": turn}
        committed.append(rows[pending] | {"quote": ""})
    # catalogue order keeps the log deterministic whatever order the fan-in returned
    order = {e.id: i for i, e in enumerate(cat.evidence)}
    observations = sorted(rows.values(), key=lambda r: order.get(r["evidence_id"], 999))
    out = {"observations": observations, "committed_now": committed, "pending": None}
    for c in committed:
        item = cat.item(c["evidence_id"])
        out = {**out, **_merge_events(out, _emit(state, {
            "type": "evidence", "evidence_id": item.id, "prompt": " ".join(item.prompt.split()),
            "state_id": c["state_id"], "label": item.state(c["state_id"]).label, "quote": c.get("quote", ""),
            "unknown": item.state(c["state_id"]).unknown,
        }))}
    return out


def _merge_events(acc: Dict, new: Dict) -> Dict:
    return {"events": (acc.get("events") or []) + (new.get("events") or [])}


# ------------------------------------------------------------------- ach + decide
def known_readings(cat: Catalogue, rows: Sequence[Dict]) -> int:
    """Diagnostic observations that actually moved something: unknowns do not count."""
    n = 0
    for r in rows:
        item = cat.item(r["evidence_id"])
        if item.kind == "diagnostic" and not item.state(r["state_id"]).unknown:
            n += 1
    return n


def enough_to_show(cat: Catalogue, rows: Sequence[Dict]) -> bool:
    """No explanation is shown before the catalogue's own minimum has been
    gathered. Travis, 2026-09-05: results after the first words read as a
    conclusion, and they are not one."""
    return known_readings(cat, rows) >= cat.min_questions


def ach_update(state: ChatState) -> Dict:
    cat = _cat()
    rows = state.get("observations") or []
    v = view(cat, rows, state.get("prev_posterior") or {})
    ready = enough_to_show(cat, rows)
    if ready:
        ev = _emit(state, {"type": "hypotheses", "ready": True, "ranked": v["ranked"], "leader": v["leader"],
                           "against_leader": v["against_leader"], "would_change": v["would_change"],
                           "readings": known_readings(cat, rows), "needed": cat.min_questions})
    else:
        ev = _emit(state, {"type": "hypotheses", "ready": False, "ranked": [], "leader": None,
                           "against_leader": [], "would_change": [],
                           "readings": known_readings(cat, rows), "needed": cat.min_questions})
    return {"posterior": v["posterior"], "ranked": v["ranked"],
            "ach": {"matrix": v["matrix"], "against_leader": v["against_leader"], "would_change": v["would_change"],
                    "leader": v["leader"]}, **ev}


def decide(state: ChatState) -> Dict:
    cat = _cat()
    # The budget counts questions put to the visitor (one per turn), not evidence held.
    step = advance(cat, observations_from(state.get("observations") or []),
                   questions_asked=max(0, int(state.get("turn_seq", 0)) - 1))
    return {"step": {"done": step.done, "evidence_id": step.evidence.id if step.evidence else None,
                     "expected_gain": round(step.expected_gain, 4), "asked": step.asked,
                     "stop_reason": step.stop_reason}}


def after_decide(state: ChatState) -> str:
    return "conclude" if state["step"]["done"] else "word_question"


# ------------------------------------------------------------- question wording
async def word_question(state: ChatState) -> Dict:
    cat = _cat()
    item = cat.item(state["step"]["evidence_id"])
    cand = await llm_calls.word_question(item, state.get("sector", ""), state.get("wording_findings") or [])
    return {"wording_candidate": cand or "", "wording_attempt": state.get("wording_attempt", 0) + 1}


def wording_gate(state: ChatState) -> Dict:
    cat = _cat()
    item = cat.item(state["step"]["evidence_id"])
    canonical = " ".join(item.prompt.split())
    cand = state.get("wording_candidate") or ""
    findings: List[str] = []
    if not cand:
        findings.append("empty")
    else:
        if not wording_acceptable(cand, canonical):
            findings.append("not one plain question under forty words that keeps the meaning")
        low = cand.lower()
        for h in cat.hypotheses:
            if h.name.lower() in low:
                findings.append(f"names a cause ({h.name})")
        if _words(cand) > 40:
            findings.append("over forty words")
    strong = not findings
    if not strong and state.get("wording_attempt", 0) < MAX_ATTEMPTS and state.get("wording_candidate"):
        return {"wording_findings": findings, "question": None}
    text = cand if strong else canonical
    q = {"evidence_id": item.id, "kind": item.kind, "text": text, "canonical": canonical,
         "options": [{"id": s.id, "label": s.label} for s in item.states]}
    ev = _emit(state, {"type": "question", "evidence_id": item.id, "text": text, "options": q["options"],
                       "expected_gain": state["step"]["expected_gain"], "asked": state["step"]["asked"],
                       "budget": cat.max_questions})
    return {"question": q, "wording_findings": findings, "pending": item.id, "question_asked": text, **ev}


def after_wording(state: ChatState) -> str:
    return "compose_reply" if state.get("question") else "word_question"


# ----------------------------------------------------------------------- reply
def _readings(state: ChatState) -> List[str]:
    cat = _cat()
    out = []
    for c in state.get("committed_now") or []:
        item = cat.item(c["evidence_id"])
        st = item.state(c["state_id"])
        out.append(f"{' '.join(item.prompt.split())} -> {st.label}")
    return out


async def compose_reply(state: ChatState) -> Dict:
    cand = await llm_calls.compose_reply(_readings(state), state["question"]["text"], state.get("reply_findings") or [])
    return {"reply_candidate": cand or "", "reply_attempt": state.get("reply_attempt", 0) + 1}


def _numbers(s: str) -> set:
    return set(re.findall(r"\d+(?:[.,]\d+)?", s or ""))


def reply_gate(state: ChatState) -> Dict:
    cat = _cat()
    cand = (state.get("reply_candidate") or "").strip()
    q = state["question"]["text"]
    findings: List[str] = []
    if not cand:
        findings.append("empty")
    else:
        if q not in cand:
            findings.append("the question is not included word for word")
        if _words(cand) > REPLY_MAX_WORDS:
            findings.append("too long")
        low = cand.lower()
        for h in cat.hypotheses:
            if h.name.lower() in low:
                findings.append(f"names a cause ({h.name})")
        allowed = _numbers(" ".join(_readings(state)) + " " + q)
        extra = _numbers(cand) - allowed
        if extra:
            findings.append("uses numbers that were not in the readings: " + ", ".join(sorted(extra)))
        if any(w in low for w in ("guarantee", "we will fix", "i will fix")):
            findings.append("promises")
    strong = not findings
    if not strong and state.get("reply_attempt", 0) < MAX_ATTEMPTS and state.get("reply_candidate"):
        return {"reply_findings": findings, "reply": ""}
    text = cand if strong else ("Noted. " + q if state.get("committed_now") else q)
    return {"reply": text, "reply_findings": findings, **_emit(state, {"type": "reply", "text": text})}


def after_reply(state: ChatState) -> str:
    return "persist" if state.get("reply") else "compose_reply"


# -------------------------------------------------------------------- conclude
def conclude(state: ChatState) -> Dict:
    cat = _cat()
    obs = observations_from(state.get("observations") or [])
    v = engine_verdict(cat, obs, currency=state.get("currency", "EUR"))
    ach = state.get("ach") or {}
    v["ach"] = {"against_leader": ach.get("against_leader", []), "would_change": ach.get("would_change", []),
                "matrix": ach.get("matrix", [])}
    v["milestones"] = [{"watch": w["prompt"], "evidence_id": w["evidence_id"]} for w in ach.get("would_change", [])]
    v["stop_reason"] = state["step"]["stop_reason"]
    # questions_asked (engine) counts evidence held; this counts questions put to the visitor
    v["questions_put"] = max(0, int(state.get("turn_seq", 0)) - 1)
    return {"verdict": v, **_emit(state, {"type": "verdict", **v})}


def _phase_name(v: Dict) -> Optional[str]:
    rm = v.get("roadmap") or {}
    cur = rm.get("current_phase")
    for ph in rm.get("phases") or []:
        if ph.get("index") == cur or ph.get("status") == "current":
            return ph.get("name")
    return None


def _facts(state: ChatState) -> Dict:
    v = state["verdict"]
    p = v.get("primary") or {}
    co = v.get("co_travelling") or {}
    cost = v.get("cost_value") or {}
    facts = {
        "most_likely_cause": {"name": p.get("name"), "summary": " ".join((p.get("summary") or "").split()),
                              "probability_percent": int(round(100 * p.get("probability", 0))),
                              "first_move": " ".join((p.get("first_move") or "").split())},
        "travels_with": {"name": co.get("name"), "probability_percent": int(round(100 * co.get("probability", 0)))} if co else None,
        "argued_against": [f"{a['prompt']} -> {a['label']}" for a in v.get("ach", {}).get("against_leader", [])][:4],
        "rests_on": [d.get("prompt") or d.get("evidence_id") for d in v.get("load_bearing", [])][:4],
        "would_change_it": [w["prompt"] for w in v.get("ach", {}).get("would_change", [])][:3],
        "phase": _phase_name(v),
        "questions_answered": v.get("questions_asked"),
        "stopped_because": v.get("stop_reason"),
    }
    if cost.get("complete"):
        facts["cost_band"] = {"low": int(cost.get("total_low", 0)), "high": int(cost.get("total_high", 0)),
                              "currency": cost.get("currency", state.get("currency", "EUR"))}
    return facts


async def narrate(state: ChatState) -> Dict:
    cand = await llm_calls.narrate(_facts(state), state.get("narration_findings") or [])
    return {"narration_candidate": cand or "", "narration_attempt": state.get("narration_attempt", 0) + 1}


def _template(facts: Dict) -> str:
    p = facts["most_likely_cause"]
    parts = [f"The most likely cause is: {p['name']}. {p['summary']}"]
    if facts.get("travels_with") and facts["travels_with"].get("name"):
        parts[0] += f" It tends to travel with: {facts['travels_with']['name']}."
    if facts.get("argued_against"):
        parts.append("What argued against it: " + "; ".join(facts["argued_against"]) + ".")
    if facts.get("rests_on"):
        parts.append("The conclusion rests on your answers about: " + "; ".join(facts["rests_on"]) + ".")
    if facts.get("would_change_it"):
        parts.append("What would change it: " + "; ".join(facts["would_change_it"]) + ".")
    tail = []
    if facts.get("phase"):
        tail.append(f"You are in {facts['phase']}.")
    if p.get("first_move"):
        tail.append(f"The first move: {p['first_move']}")
    if tail:
        parts.append(" ".join(tail))
    return "\n\n".join(parts)


def narration_gate(state: ChatState) -> Dict:
    cat = _cat()
    facts = _facts(state)
    cand = (state.get("narration_candidate") or "").strip()
    findings: List[str] = []
    if not cand:
        findings.append("empty")
    else:
        low = cand.lower()
        allowed_names = {(facts["most_likely_cause"].get("name") or "").lower()}
        if facts.get("travels_with"):
            allowed_names.add((facts["travels_with"].get("name") or "").lower())
        for h in cat.hypotheses:
            if h.name.lower() in low and h.name.lower() not in allowed_names:
                findings.append(f"names a cause that is not in the result ({h.name})")
        allowed_nums = _numbers(str(facts))
        extra = _numbers(cand) - allowed_nums
        if extra:
            findings.append("uses numbers that are not in the facts: " + ", ".join(sorted(extra)))
        if _words(cand) > NARRATION_MAX_WORDS:
            findings.append("too long")
        fm = (facts["most_likely_cause"].get("first_move") or "").lower()
        if fm and not any(w in low for w in fm.split()[:3] if len(w) > 3):
            findings.append("does not mention the first move")
        if facts.get("phase") and facts["phase"].split("·")[-1].strip().lower() not in low:
            findings.append("does not name the phase")
        if "http" in low or "€" in cand and not facts.get("cost_band"):
            findings.append("links or prices that are not in the facts")
    strong = not findings
    if not strong and state.get("narration_attempt", 0) < MAX_ATTEMPTS and state.get("narration_candidate"):
        return {"narration_findings": findings, "reply": ""}
    text = cand if strong else _template(facts)
    return {"reply": text, "narration_findings": findings, "finished": True,
            **_emit(state, {"type": "reply", "text": text, "final": True})}


def after_narration(state: ChatState) -> str:
    return "persist" if state.get("reply") else "narrate"


# ---------------------------------------------------------------------- persist
def persist(state: ChatState) -> Dict:
    history = list(state.get("history") or [])
    history.append({"role": "assistant", "text": state.get("reply", ""), "seq": state.get("turn_seq", 0),
                    "evidence_ids": [c["evidence_id"] for c in state.get("committed_now") or []]})
    return {"history": history, "prev_posterior": state.get("posterior") or {}}
