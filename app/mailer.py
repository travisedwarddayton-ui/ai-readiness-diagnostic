"""Puts a downloaded report in front of a person.

Every completed diagnostic is already written to the lakehouse, but a row in a
table is something you have to go and look at. When a visitor thinks the report
is worth keeping, that is the strongest signal this funnel produces, and it
should arrive rather than wait.

Two rules, and they are the opposite of the lakehouse write:

  - **Fail open.** The visitor's download must never depend on SMTP. A dead mail
    path costs visibility, never the report.
  - **Send once per session.** Someone clicking download three times is one
    event, not three.

⚠️ Two things to know about where this lands:

  1. A Sieve rule on the account files notifications into **Folders/RealTimeData**,
     not INBOX. Look there.
  2. **No visitor address is captured at download time.** The page promises no
     sign up and means it. So this is an alert saying somebody took a report and
     what it said, not a lead you can reply to. It becomes contactable only if
     they go on to the commission form, which arrives separately with their
     address on it.

Goes out through the local Proton Bridge on loopback, logged in as the account
and sending as the custom domain address. The password is read from the one file
on this box that already holds it rather than copied into a second one.
"""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Dict, Tuple

from .config import settings

log = logging.getLogger("rdx.mailer")


def _money(n) -> str:
    try:
        return f"{float(n):,.0f}"
    except (TypeError, ValueError):
        return "0"


def _summary(verdict: Dict, *, reference: str, sector: str = "", stop_reason: str = "") -> Tuple[str, str]:
    """Subject and body. The body repeats what the attachment says, so the whole
    thing is readable on a phone without opening a PDF."""
    p = verdict.get("primary") or {}
    co = verdict.get("co_travelling") or {}
    cost = verdict.get("cost_value") or {}
    road = verdict.get("roadmap") or {}
    pct = round(float(p.get("probability", 0)) * 100)

    band = ""
    if cost.get("total_high"):
        band = (f"{cost.get('currency', '')} {_money(cost.get('total_low'))} to "
                f"{_money(cost.get('total_high'))} a year")
        if not cost.get("complete"):
            band += " (a floor, some inputs were left blank)"

    subject = f"Report taken: {p.get('name', 'diagnostic')} ({pct}%)"
    if road.get("current_name"):
        subject += f", {road['current_name']}"

    lines = [
        "Somebody finished the diagnostic and downloaded the report.",
        "",
        f"Reference       {reference}",
        f"Sector          {sector or 'not given'}",
        f"Questions       {verdict.get('questions_asked', 0)}",
        f"Stopped because {stop_reason or 'the answer had settled'}",
        "",
        f"Most likely     {p.get('name', '')} at {pct} percent",
    ]
    if co:
        lines.append(f"Travels with    {co.get('name', '')} at "
                     f"{round(float(co.get('probability', 0)) * 100)} percent")
    if road.get("current_name"):
        lines.append(f"Roadmap         {road['current_name']}")
        if road.get("headline"):
            lines.append(f"                {road['headline']}")
    if band:
        lines.append(f"Costing them    {band}")

    answers = verdict.get("answers") or []
    if answers:
        lines += ["", "What they said:"]
        for a in answers:
            lines.append(f"  {a.get('label', '')}"
                         f"   <- {' '.join(str(a.get('prompt', '')).split())[:88]}")

    lines += [
        "",
        "No address was captured. The page promises no sign up, so this is an",
        "alert rather than a lead you can answer. If they go on to commission,",
        "that arrives separately with their address on it.",
        "",
        "The full report is attached.",
    ]
    return subject, "\n".join(lines)


def send_report(
    pdf: bytes,
    verdict: Dict,
    *,
    reference: str,
    sector: str = "",
    stop_reason: str = "",
    filename: str = "readiness-diagnostic.pdf",
) -> Tuple[bool, str]:
    """Best effort. Returns a status for the log and never raises."""
    if not settings.email_enabled:
        return False, "disabled"
    if not settings.mail_to:
        return False, "no_recipient"

    subject, body = _summary(verdict, reference=reference, sector=sector,
                             stop_reason=stop_reason)
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.mail_from
    msg["To"] = settings.mail_to
    msg.set_content(body)
    msg.add_attachment(pdf, maintype="application", subtype="pdf", filename=filename)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=25) as s:
            s.ehlo()
            try:
                s.starttls()
                s.ehlo()
            except smtplib.SMTPException:
                pass                      # Bridge on loopback may not offer STARTTLS
            if settings.smtp_user:
                s.login(settings.smtp_user, settings.smtp_pass)
            s.send_message(msg)
        log.info("report %s mailed to the studio", reference)
        return True, "sent"
    except Exception as e:  # noqa: BLE001
        # Deliberately swallowed. The visitor already has their PDF.
        log.warning("report %s send failed: %s", reference, type(e).__name__)
        return False, f"failed:{type(e).__name__}"
