"""The phased roadmap, and where this company actually sits on it.

The roadmap itself is generic. It is the same five phases for everyone, and it
is meant to be given away, forwarded and copied. What cannot be copied is
knowing which phase a particular company is in, and that comes from the
diagnosis.

**Phases are the precedence relation.** They are totally ordered by what each
one makes possible, so a separate dependency graph between causes would be a
second place to encode the same fact. You cannot agree definitions across
systems you cannot search; you cannot instrument a process nobody owns. That
ordering is a property of the domain, not of the company, which is why it can be
published for free without giving anything away.

The consequence that produces the whole sales argument: a company's position is
the LOWEST phase carrying real probability mass, not the phase of its most
likely cause. A phase 0 problem at fifteen percent still blocks a phase 2
problem at fifty, because the phase 2 work cannot hold without it. That is what
lets the report say "you are in phase one and buying phase four tools".
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

# A cause has to carry at least this much of the posterior before it is allowed
# to place the company in its phase. Without a floor, a two percent tail cause
# would drag everyone back to phase zero.
MASS_FLOOR = 0.10


@dataclass(frozen=True)
class Phase:
    index: int
    name: str
    becomes_possible: str
    exit_condition: str
    skipping_costs: str


def build(
    phases: Sequence[Phase],
    causes: Sequence[Dict],
    *,
    mass_floor: float = MASS_FLOOR,
) -> Dict:
    """Place the company on the roadmap and annotate each phase with its own
    causes. `causes` is the ranked list from the verdict, each carrying a
    `phase` index."""
    if not phases:
        return {"phases": [], "current_phase": None, "headline": ""}

    live = [c for c in causes if c.get("probability", 0.0) >= mass_floor]
    # Fall back to the single most likely cause when everything is diffuse, so
    # a very uncertain interview still lands somewhere rather than nowhere.
    if not live and causes:
        live = [causes[0]]

    live_phases = [int(c.get("phase", 0)) for c in live]
    current = min(live_phases) if live_phases else 0
    furthest = max(live_phases) if live_phases else 0

    out_phases: List[Dict] = []
    for p in phases:
        here = [c for c in causes if int(c.get("phase", 0)) == p.index]
        here_live = [c for c in here if c.get("probability", 0.0) >= mass_floor]
        out_phases.append({
            "index": p.index,
            "name": p.name,
            # So a diagnosed visitor can click straight through to the full
            # write up of the phase they landed in.
            "slug": p.slug,
            "short": p.short,
            "becomes_possible": p.becomes_possible,
            "exit_condition": p.exit_condition,
            "skipping_costs": p.skipping_costs,
            "outcome_artefact": p.outcome.get("artefact", ""),
            "outcome_what": p.outcome.get("what", ""),
            "outcome_principle": p.outcome.get("principle", ""),
            "status": "cleared" if p.index < current else ("current" if p.index == current else "later"),
            "causes": [
                {"id": c["id"], "name": c["name"], "probability": c["probability"],
                 "first_move": c.get("first_move", "")}
                for c in here_live
            ],
            # Everything in the catalogue that belongs to this phase, so the
            # generic roadmap reads as a roadmap even where this company is clean.
            "all_causes": [{"id": c["id"], "name": c["name"]} for c in here],
        })

    headline = ""
    if furthest > current:
        cur_name = phases[current].name if current < len(phases) else ""
        far_name = phases[furthest].name if furthest < len(phases) else ""
        headline = (
            f"You are in {cur_name}, and carrying problems from {far_name}. "
            f"The later work will not hold until the earlier phase is closed."
        )

    return {
        "phases": out_phases,
        "current_phase": current,
        "furthest_phase": furthest,
        "current_name": phases[current].name if current < len(phases) else "",
        "headline": headline,
        "mass_floor": mass_floor,
    }
