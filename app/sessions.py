"""In process session store.

The observation log is the state, so this is a cache rather than a database:
losing it costs the visitor their place, not the correctness of anything. Each
session is isolated by an unguessable id and nothing crosses between them.
"""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .config import settings


@dataclass
class Session:
    id: str
    created: float
    updated: float
    observations: List[Dict] = field(default_factory=list)
    sector: str = ""
    currency: str = "EUR"
    pending: Optional[str] = None
    question_asked: str = ""
    finished: bool = False
    ip_hash: str = ""
    # Kept so the PDF can be rendered on demand without recomputing or storing
    # the document. Lives only as long as the session.
    verdict: Optional[Dict] = None
    reference: str = ""
    stop_reason: str = ""
    # One download event per session, however many times they press the button.
    report_mailed: bool = False
    # Conversation channel (the ACH chat). The form leaves these empty.
    channel: str = "form"
    history: List[Dict] = field(default_factory=list)
    turn_seq: int = 0
    prev_posterior: Dict = field(default_factory=dict)
    # The events of the last turn, so a repeated turn_seq replays instead of re-running.
    last_events: List[Dict] = field(default_factory=list)


class SessionStore:
    def __init__(self) -> None:
        self._s: Dict[str, Session] = {}

    def create(self, *, sector: str = "", currency: str = "EUR", ip_hash: str = "") -> Session:
        self._evict()
        now = time.time()
        sid = secrets.token_urlsafe(24)
        s = Session(id=sid, created=now, updated=now, sector=sector,
                    currency=currency, ip_hash=ip_hash)
        self._s[sid] = s
        return s

    def get(self, sid: str) -> Optional[Session]:
        s = self._s.get(sid)
        if s and time.time() - s.updated > settings.session_ttl_s:
            self._s.pop(sid, None)
            return None
        return s

    def touch(self, s: Session) -> None:
        s.updated = time.time()

    def _evict(self) -> None:
        cutoff = time.time() - settings.session_ttl_s
        for sid in [k for k, v in self._s.items() if v.updated < cutoff]:
            self._s.pop(sid, None)

    def __len__(self) -> int:
        return len(self._s)


store = SessionStore()
