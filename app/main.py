"""HTTP surface for the readiness diagnostic.

Contract is small on purpose, so the page and the service can move separately:

    GET  /health          liveness, including whether the 4090 is serving
    POST /session         open an interview, returns the first question
    POST /answer          submit one answer, returns the next question or the verdict
    GET  /catalogue       hypotheses and quadrant coordinates, for rendering

One 4090 is the entire capacity of this service, so concurrency is capped and
rate limits are per client rather than global.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from . import mailer, report, store
from .config import settings
from .graph import catalogue, turn
from .llm import healthy
from .sessions import store as sessions
from .chat import api as chat_api

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("rdx.api")

app = FastAPI(title="Readiness diagnostic", version="1.0.0", docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["content-type"],
)

_gen = asyncio.Semaphore(settings.max_concurrent_generations)
_hits: Dict[str, Deque[float]] = defaultdict(deque)


def client_hash(request: Request) -> str:
    ip = (request.headers.get("cf-connecting-ip")
          or request.headers.get("x-forwarded-for", "").split(",")[0].strip()
          or (request.client.host if request.client else "unknown"))
    return hashlib.sha256((settings.ip_hash_salt + ip).encode()).hexdigest()[:32]


def rate_limit(bucket: str, who: str, limit: int) -> None:
    q = _hits[f"{bucket}:{who}"]
    now = time.time()
    while q and now - q[0] > settings.rate_window_s:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(429, "Too many requests. Try again shortly.")
    q.append(now)


class StartBody(BaseModel):
    sector: str = Field("", max_length=120)
    currency: str = Field("EUR", max_length=8)


class AnswerBody(BaseModel):
    session_id: str = Field(..., max_length=64)
    answer: str = Field("", max_length=2000)


@app.get("/health")
async def health():
    cat = catalogue()
    return {
        "ok": True,
        "model": settings.llm_model,
        "model_ready": await healthy(),
        "catalogue": f"{cat.id}@{cat.version}",
        "hypotheses": len(cat.hypotheses),
        "diagnostic_items": len(cat.diagnostic),
        "sessions_open": len(sessions),
    }


@app.get("/catalogue")
async def read_catalogue():
    """Hypotheses and their quadrant coordinates. No likelihoods: the matrix is
    the intellectual property and is never served to a browser."""
    cat = catalogue()
    return {
        "id": cat.id,
        "version": cat.version,
        "title": cat.title,
        "max_questions": cat.max_questions,
        "hypotheses": [
            {"id": h.id, "name": h.name, "summary": " ".join(h.summary.split()),
             "layer": h.layer, "domain": h.domain}
            for h in cat.hypotheses
        ],
    }


async def _run(payload: Dict) -> Dict:
    try:
        async with asyncio.timeout(settings.queue_wait_s + settings.llm_timeout_s):
            async with _gen:
                return await turn.ainvoke(payload)
    except TimeoutError as e:
        raise HTTPException(503, "The model is busy. Try again in a moment.") from e


@app.post("/session")
async def start(body: StartBody, request: Request):
    who = client_hash(request)
    rate_limit("session", who, settings.max_sessions_per_window)
    s = sessions.create(sector=body.sector, currency=body.currency or "EUR", ip_hash=who)

    result = await _run({"observations": [], "pending": None, "answer": "",
                         "sector": s.sector, "currency": s.currency})
    s.observations = result.get("observations", [])
    q = result.get("question") or {}
    s.pending = q.get("evidence_id")
    s.question_asked = q.get("text", "")
    sessions.touch(s)
    return {"session_id": s.id, **{k: v for k, v in result.items() if k != "observations"}}


@app.post("/answer")
async def answer(body: AnswerBody, request: Request):
    who = client_hash(request)
    rate_limit("turn", who, settings.max_turns_per_window)

    s = sessions.get(body.session_id)
    if s is None:
        raise HTTPException(404, "That session has expired. Start again.")
    if s.finished:
        raise HTTPException(409, "That diagnostic is already complete.")
    if not s.pending:
        raise HTTPException(409, "No question is outstanding.")

    result = await _run({
        "observations": s.observations,
        "pending": s.pending,
        "answer": body.answer,
        "question_asked": s.question_asked,
        "sector": s.sector,
        "currency": s.currency,
    })
    s.observations = result.get("observations", s.observations)
    sessions.touch(s)

    if result.get("done"):
        s.finished = True
        s.pending = None
        # A completed diagnostic is a lead. The write comes first, and a failed
        # write is reported rather than hidden behind a cheerful 200.
        try:
            ref = store.persist_verdict(
                session_id=s.id, observations=s.observations,
                verdict=result["verdict"], sector=s.sector, currency=s.currency,
                ip_hash=s.ip_hash, stop_reason=result.get("stop_reason", ""),
            )
        except store.StoreUnavailable as e:
            log.error("refusing to report success on an unstored diagnostic: %s", e)
            raise HTTPException(503, "Could not save your result. Nothing was lost, please retry.") from e
        s.verdict = result["verdict"]
        s.reference = ref
        s.stop_reason = result.get("stop_reason", "")
        return {"reference": ref, **{k: v for k, v in result.items() if k != "observations"}}

    q = result.get("question") or {}
    s.pending = q.get("evidence_id")
    s.question_asked = q.get("text", "")
    return {k: v for k, v in result.items() if k != "observations"}


@app.get("/report/{session_id}.pdf")
async def download(session_id: str, request: Request, background: BackgroundTasks):
    """The forwardable artefact. The session id is the access control: it is an
    unguessable token and it is never listed anywhere, so possession of the link
    is possession of the result."""
    rate_limit("report", client_hash(request), settings.max_turns_per_window)
    s = sessions.get(session_id)
    if s is None or not s.verdict:
        raise HTTPException(
            404,
            "That result is no longer available. Results are held for a couple of "
            "hours; run the diagnostic again to get a fresh copy.",
        )
    try:
        pdf = report.build_pdf(
            s.verdict, reference=s.reference, sector=s.sector, stop_reason=s.stop_reason
        )
    except Exception as e:  # noqa: BLE001
        log.error("pdf render failed for %s: %s", session_id, e)
        raise HTTPException(500, "The report could not be produced.") from e

    cause = (s.verdict.get("primary") or {}).get("id", "diagnostic")
    name = f"readiness-diagnostic-{cause}-{s.reference or 'result'}.pdf"

    # Someone thinking the report is worth keeping is the strongest signal this
    # funnel produces, so it goes to a person rather than waiting in a table.
    # In the background and fail open: the download never depends on SMTP.
    if not s.report_mailed:
        s.report_mailed = True
        background.add_task(
            mailer.send_report, pdf, s.verdict,
            reference=s.reference, sector=s.sector,
            stop_reason=s.stop_reason, filename=name,
        )
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{name}"',
            "Cache-Control": "private, no-store",
        },
    )


# The ACH conversation shares the rate limits and the generation semaphore.
chat_api.install(app, client_hash=client_hash, rate_limit=rate_limit, gen_semaphore=_gen)
