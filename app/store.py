"""Persistence into the existing Deathstar-Lakehouse RealtimeData tenant.

Two different failure postures, deliberately:
  - Interview turns are NOT persisted per turn. The observation log lives with
    the session and is written once, at the end. A storage hiccup must never
    cost a visitor their interview.
  - A completed diagnostic IS a lead, so the write comes first and a failure is
    reported as a failure. A cheerful 200 over a lost lead is how the ask
    service ended up with zero rows for three weeks.

Writes are idempotent on a content hash, so replaying a session converges
rather than duplicating.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from typing import Dict, List, Optional

from .config import settings

log = logging.getLogger("rdx.store")

SESSIONS = "rdx_sessions"
ANSWERS = "rdx_answers"
CHAT_TURNS = "rdx_chat_turns"


class StoreUnavailable(RuntimeError):
    """The lakehouse could not be written. Never swallowed on a lead path."""


def _db():
    import lancedb

    return lancedb.connect(settings.lakehouse_uri)


def _key(session_id: str, observations: List[Dict]) -> str:
    blob = session_id + "|" + json.dumps(observations, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:32]


def _upsert(db, name: str, rows: List[Dict], key_field: str = "key") -> None:
    # table_names() is paginated in current LanceDB (default limit 10) and the
    # tenant has grown past that, so existence is tested by opening, not listing.
    try:
        t = db.open_table(name)
    except Exception:  # noqa: BLE001  (no such table)
        t = None
    if t is not None:
        keys = [r[key_field] for r in rows]
        quoted = ", ".join("'" + k.replace("'", "") + "'" for k in keys)
        try:
            t.delete(f"{key_field} IN ({quoted})")
        except Exception:  # first write on an empty table has nothing to delete
            pass
        t.add(rows)
    else:
        db.create_table(name, rows)


def persist_verdict(
    *,
    session_id: str,
    observations: List[Dict],
    verdict: Dict,
    sector: str,
    currency: str,
    ip_hash: str,
    stop_reason: str,
) -> str:
    """Write a completed diagnostic. Returns the reference shown to the visitor."""
    if not settings.persist_enabled:
        return _key(session_id, observations)[:8]

    key = _key(session_id, observations)
    now = time.time()
    primary = verdict.get("primary") or {}
    cost = verdict.get("cost_value") or {}

    session_row = {
        "key": key,
        "session_id": session_id,
        "created_at": now,
        "catalogue_id": verdict.get("catalogue", {}).get("id", ""),
        "catalogue_version": verdict.get("catalogue", {}).get("version", ""),
        "sector": sector,
        "currency": currency,
        "ip_hash": ip_hash,
        "questions_asked": int(verdict.get("questions_asked", 0)),
        "stop_reason": stop_reason,
        "entropy_bits": float(verdict.get("entropy_bits", 0.0)),
        "primary_cause": primary.get("id", ""),
        "primary_probability": float(primary.get("probability", 0.0)),
        "co_travelling": (verdict.get("co_travelling") or {}).get("id", ""),
        "cost_low": float(cost.get("total_low", 0)),
        "cost_high": float(cost.get("total_high", 0)),
        "cost_complete": bool(cost.get("complete", False)),
        # The full posterior is kept so the priors can be recalibrated later
        # from real completions. That dataset is the actual moat.
        "posterior_json": json.dumps(verdict.get("causes", [])),
    }
    answer_rows = [
        {
            "key": f"{key}:{i}",
            "session_id": session_id,
            "seq": i,
            "evidence_id": o.get("evidence_id", ""),
            "state_id": o.get("state_id", ""),
            # Verbatim text is NOT stored. The state is the datum; free text is
            # where a visitor accidentally puts a name or a client's identity.
            "answered_free_text": bool(o.get("raw")),
        }
        for i, o in enumerate(observations)
    ]

    try:
        db = _db()
        _upsert(db, SESSIONS, [session_row])
        if answer_rows:
            _upsert(db, ANSWERS, answer_rows)
    except Exception as e:  # noqa: BLE001
        log.error("lakehouse write failed for %s: %s", session_id, e)
        raise StoreUnavailable(str(e)) from e

    return key[:8]


def persist_chat_turns(*, session_id: str, history: List[Dict], ip_hash: str, channel: str = "chat") -> None:
    """The conversation's assistant side and the evidence each turn produced.
    The visitor's words are NOT stored, same rule as rdx_answers: the state is
    the datum, the free text is where names end up. Idempotent per (session, seq).
    Failure is logged, never raised: the verdict write is the lead, this is context."""
    if not settings.persist_enabled or not history:
        return
    now = time.time()
    rows = []
    for h in history:
        if h.get("role") != "assistant":
            continue
        rows.append({
            "key": f"{session_id}:{int(h.get('seq', 0))}",
            "session_id": session_id,
            "channel": channel,
            "seq": int(h.get("seq", 0)),
            "assistant_text": (h.get("text") or "")[:4000],
            "evidence_ids_json": json.dumps(h.get("evidence_ids") or []),
            "ip_hash": ip_hash,
            "created_at": now,
        })
    if not rows:
        return
    try:
        _upsert(_db(), CHAT_TURNS, rows)
    except Exception as e:  # noqa: BLE001
        log.warning("chat turns not stored for %s: %s", session_id, e)
