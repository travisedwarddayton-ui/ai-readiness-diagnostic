"""HTTP surface of the conversation: a session opener and one streamed turn.

Kept out of main.py so the form's endpoints stay exactly as they were. Mounted
by main.py as a router.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import AsyncIterator, Dict, Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from engine.controller import advance
from engine.inference import prior, ranked

from .. import elicit, store
from ..config import settings
from ..graph import catalogue
from ..sessions import store as sessions
from .graph import conversation

log = logging.getLogger("rdx.chat.api")
router = APIRouter(prefix="/chat")

OPENER = ("Tell me, in your own words, what is not working with your data or your AI: what you tried, "
          "what happened, and what it costs you. I will ask only what separates the possible explanations, "
          "and I will not name one until there is enough to go on.")

SSE_HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"}


class ChatStartBody(BaseModel):
    sector: str = Field(default="", max_length=120)
    currency: str = Field(default="EUR", max_length=8)


class ChatTurnBody(BaseModel):
    session_id: str = Field(min_length=8, max_length=64)
    message: str = Field(min_length=1, max_length=4000)
    turn_seq: int = Field(ge=1, le=200)


def _sse(event: Dict) -> str:
    return f"data: {json.dumps(event, separators=(',', ':'), ensure_ascii=False)}\n\n"


def _hypotheses(cat) -> list:
    return [{"id": h.id, "name": h.name, "phase": h.phase, "probability": round(p, 4), "delta": 0.0}
            for h, p in ((cat.hypothesis(hid), p) for hid, p in ranked(prior(cat)))]


def install(app, *, client_hash, rate_limit, gen_semaphore: asyncio.Semaphore) -> None:
    @router.post("/session")
    async def start(body: ChatStartBody, request: Request):
        who = client_hash(request)
        rate_limit("session", who, settings.max_sessions_per_window)
        cat = catalogue()
        s = sessions.create(sector=body.sector, currency=body.currency or "EUR", ip_hash=who)
        s.channel = "chat"
        step = advance(cat, [])
        text = await elicit.render(step.evidence, sector=s.sector, asked_count=0)
        s.pending = step.evidence.id
        s.question_asked = text
        s.turn_seq = 0
        opener = OPENER + " To start: " + text
        s.history = [{"role": "assistant", "text": opener, "seq": 0, "evidence_ids": []}]
        sessions.touch(s)
        return {
            "session_id": s.id,
            "opener": opener,
            "question": {"evidence_id": step.evidence.id, "text": text,
                         "options": [{"id": st.id, "label": st.label} for st in step.evidence.states]},
            "hypotheses": [],            # nothing is ranked before the evidence exists
            "needed": cat.min_questions,
            "budget": cat.max_questions,
        }

    @router.post("/turn")
    async def turn(body: ChatTurnBody, request: Request):
        who = client_hash(request)
        rate_limit("turn", who, settings.max_turns_per_window)
        s = sessions.get(body.session_id)
        if s is None or s.channel != "chat":
            raise HTTPException(404, "That conversation has expired. Start again.")
        if body.turn_seq == s.turn_seq and s.last_events:
            # Idempotent replay: the client re-sent the last turn, finished or not.
            async def replay() -> AsyncIterator[str]:
                for e in s.last_events:
                    yield _sse(e)
            return StreamingResponse(replay(), media_type="text/event-stream", headers=SSE_HEADERS)
        if s.finished:
            raise HTTPException(409, "That conversation is complete.")
        if body.turn_seq != s.turn_seq + 1:
            raise HTTPException(409, f"Expected turn {s.turn_seq + 1}.")

        state = {
            "session_id": s.id, "turn_seq": body.turn_seq, "sector": s.sector, "currency": s.currency,
            "message": body.message, "history": s.history, "observations": s.observations,
            "pending": s.pending, "question_asked": s.question_asked, "prev_posterior": s.prev_posterior,
            "claims": [], "events": [],
        }

        async def gen() -> AsyncIterator[str]:
            events = []
            final: Optional[Dict] = None
            try:
                async with asyncio.timeout(settings.queue_wait_s + 4 * settings.llm_timeout_s):
                    async with gen_semaphore:
                        async for mode, chunk in conversation.astream(state, stream_mode=["custom", "values"]):
                            if mode == "custom":
                                events.append(chunk)
                                yield _sse(chunk)
                            else:
                                final = chunk
            except TimeoutError:
                yield _sse({"type": "error", "message": "timeout"})
                return
            except Exception:  # noqa: BLE001
                log.exception("conversation turn failed")
                yield _sse({"type": "error", "message": "turn_failed"})
                return
            if not final:
                yield _sse({"type": "error", "message": "no_result"})
                return

            s.observations = final.get("observations", s.observations)
            s.history = final.get("history", s.history)
            s.pending = final.get("pending")
            s.question_asked = final.get("question_asked", "")
            s.prev_posterior = final.get("prev_posterior", {})
            s.turn_seq = body.turn_seq
            reference = ""
            if final.get("finished"):
                s.finished = True
                s.pending = None
                s.verdict = final.get("verdict")
                s.stop_reason = (final.get("step") or {}).get("stop_reason", "")
                try:
                    reference = store.persist_verdict(
                        session_id=s.id, observations=s.observations, verdict=s.verdict,
                        sector=s.sector, currency=s.currency, ip_hash=s.ip_hash, stop_reason=s.stop_reason)
                    s.reference = reference
                except store.StoreUnavailable as e:
                    log.error("verdict not stored for chat %s: %s", s.id, e)
                    yield _sse({"type": "error", "message": "not_stored"})
                store.persist_chat_turns(session_id=s.id, history=s.history, ip_hash=s.ip_hash)
            done = {"type": "done", "session_id": s.id, "asked": (final.get("step") or {}).get("asked", 0),
                    "budget": catalogue().max_questions, "finished": bool(final.get("finished")),
                    "reference": reference}
            events.append(done)
            s.last_events = events
            sessions.touch(s)
            yield _sse(done)

        return StreamingResponse(gen(), media_type="text/event-stream", headers=SSE_HEADERS)

    app.include_router(router)
