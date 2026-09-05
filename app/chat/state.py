"""State of one conversational turn. Every field typed; reducers only where
fan-in or accumulation needs them."""
from __future__ import annotations

import operator
from typing import Annotated, Any, Dict, List, Optional, TypedDict


class Claim(TypedDict, total=False):
    evidence_id: str
    state_id: str
    quote: str
    confident: bool
    source: str          # scope | refine


class ChatState(TypedDict, total=False):
    session_id: str
    turn_seq: int
    sector: str
    currency: str
    message: str
    history: List[Dict[str, Any]]
    observations: List[Dict[str, Any]]      # one row per evidence id
    pending: Optional[str]
    question_asked: str
    prev_posterior: Dict[str, float]

    candidates: List[str]
    claims: Annotated[List[Claim], operator.add]
    claims_verified: List[Claim]
    grounded: List[Claim]
    dropped: List[Dict[str, Any]]
    extract_attempt: int
    committed_now: List[Dict[str, Any]]

    posterior: Dict[str, float]
    ranked: List[Any]
    ach: Dict[str, Any]
    step: Dict[str, Any]

    question: Optional[Dict[str, Any]]
    wording_candidate: str
    wording_attempt: int
    wording_findings: List[str]

    reply: str
    reply_candidate: str
    reply_attempt: int
    reply_findings: List[str]

    verdict: Optional[Dict[str, Any]]
    narration_candidate: str
    narration_attempt: int
    narration_findings: List[str]

    events: Annotated[List[Dict[str, Any]], operator.add]
    finished: bool
    reference: str
