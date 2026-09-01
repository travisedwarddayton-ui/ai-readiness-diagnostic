"""Environment driven settings. No secrets hardcoded, nothing here is logged."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _secret(name: str, file_name: str) -> str:
    """A secret given directly, or read from the file the env points at. Pointing
    at the one file that already holds it beats copying it into a second."""
    direct = os.getenv(name, "")
    if direct:
        return direct
    path = os.getenv(file_name, "")
    if not path:
        return ""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def _csv(name: str, default: str) -> List[str]:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


@dataclass(frozen=True)
class Settings:
    # ---- local model on the 4090 (vLLM, OpenAI compatible) ----
    # Served id is the stable name; the weights behind it have been swapped
    # before and consumers are not meant to notice.
    llm_base_url: str = os.getenv("RDX_LLM_BASE_URL", "http://127.0.0.1:8000/v1")
    llm_model: str = os.getenv("RDX_LLM_MODEL", "qwen3-30b")
    llm_api_key: str = os.getenv("RDX_LLM_API_KEY", "not-needed")
    llm_timeout_s: int = _int("RDX_LLM_TIMEOUT_S", 90)
    llm_temperature: float = float(os.getenv("RDX_LLM_TEMPERATURE", "0.2"))
    llm_max_tokens: int = _int("RDX_LLM_MAX_TOKENS", 400)

    # ---- catalogue ----
    catalogue_path: str = os.getenv(
        "RDX_CATALOGUE", str(ROOT / "catalogues" / "ai_readiness_v1.yaml")
    )

    # ---- service ----
    host: str = os.getenv("RDX_HOST", "127.0.0.1")
    port: int = _int("RDX_PORT", 8146)
    allowed_origins: List[str] = field(default_factory=lambda: _csv(
        "RDX_ALLOWED_ORIGINS",
        "https://realtimedata.ai,https://www.realtimedata.ai,https://realtimedata-ai.web.app",
    ))

    # ---- abuse control: one 4090 is the entire capacity ----
    max_sessions_per_window: int = _int("RDX_RATE_SESSIONS", 5)
    max_turns_per_window: int = _int("RDX_RATE_TURNS", 60)
    rate_window_s: int = _int("RDX_RATE_WINDOW_S", 600)
    max_concurrent_generations: int = _int("RDX_MAX_CONCURRENCY", 4)
    queue_wait_s: int = _int("RDX_QUEUE_WAIT_S", 25)
    max_input_chars: int = _int("RDX_MAX_INPUT_CHARS", 600)
    session_ttl_s: int = _int("RDX_SESSION_TTL_S", 7200)

    # ---- persistence (Deathstar-Lakehouse, existing RealtimeData tenant) ----
    lakehouse_uri: str = os.getenv(
        "RDX_LAKEHOUSE_URI", "/mnt/projects/Deathstar-Lakehouse/lance/RealtimeData"
    )
    persist_enabled: bool = os.getenv("RDX_PERSIST", "1") == "1"

    # ---- email, through the local Proton Bridge on loopback ----
    # ⚠️ A Sieve rule files these into Folders/RealTimeData, not INBOX.
    email_enabled: bool = os.getenv("RDX_EMAIL", "0") == "1"
    smtp_host: str = os.getenv("RDX_SMTP_HOST", "127.0.0.1")
    smtp_port: int = _int("RDX_SMTP_PORT", 1025)
    smtp_user: str = os.getenv("RDX_SMTP_USER", "")
    smtp_pass: str = field(default_factory=lambda: _secret("RDX_SMTP_PASS", "RDX_SMTP_PASS_FILE"))
    mail_from: str = os.getenv("RDX_MAIL_FROM", "travis.dayton@realtimedata.ai")
    mail_to: str = os.getenv("RDX_MAIL_TO", "travis.dayton@realtimedata.ai")

    # ---- privacy ----
    ip_hash_salt: str = os.getenv("RDX_IP_SALT", "")


settings = Settings()
