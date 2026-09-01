"""Load and validate a catalogue from YAML.

The catalogue is data, not code, which is what lets the same engine serve a
different subject by swapping one file. Validation is strict and fails closed:
a catalogue that references a hypothesis that does not exist, or that contains
an evidence item with no discriminating power at all, is rejected at load rather
than producing quiet nonsense at interview time.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import yaml

from .types import Catalogue, Evidence, Hypothesis, Phase, State

LAYERS = {"upstream", "downstream"}
DOMAINS = {"organisational", "technical"}
KINDS = {"diagnostic", "valuation"}


class CatalogueError(ValueError):
    """The catalogue is not usable. Never fall back to a default."""


def load(path: str | Path) -> Catalogue:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise CatalogueError(f"{path}: top level must be a mapping")

    hypotheses = tuple(_hypothesis(h, i) for i, h in enumerate(raw.get("hypotheses") or []))
    if len(hypotheses) < 2:
        raise CatalogueError("a catalogue needs at least two competing hypotheses")
    hids = {h.id for h in hypotheses}
    if len(hids) != len(hypotheses):
        raise CatalogueError("duplicate hypothesis id")

    evidence = tuple(_evidence(e, hids, i) for i, e in enumerate(raw.get("evidence") or []))
    eids = {e.id for e in evidence}
    if len(eids) != len(evidence):
        raise CatalogueError("duplicate evidence id")
    if not any(e.kind == "diagnostic" for e in evidence):
        raise CatalogueError("a catalogue needs at least one diagnostic item")

    phases = tuple(_phase(p, i) for i, p in enumerate(raw.get("phases") or []))
    for h in hypotheses:
        if phases and not (0 <= h.phase < len(phases)):
            raise CatalogueError(f"{h.id}: phase {h.phase} is outside the {len(phases)} phases defined")

    cat = Catalogue(
        id=str(raw.get("id") or "unnamed"),
        version=str(raw.get("version") or "0"),
        title=str(raw.get("title") or ""),
        hypotheses=hypotheses,
        evidence=evidence,
        max_questions=int(raw.get("max_questions", 14)),
        min_questions=int(raw.get("min_questions", 6)),
        confidence_stop=float(raw.get("confidence_stop", 0.55)),
        min_information_gain=float(raw.get("min_information_gain", 0.02)),
        phases=phases,
    )
    if cat.min_questions > cat.max_questions:
        raise CatalogueError("min_questions exceeds max_questions")
    return cat


def _phase(d: Dict, i: int) -> Phase:
    try:
        name = d["name"]
    except (KeyError, TypeError) as e:
        raise CatalogueError(f"phase {i}: missing {e}") from e
    moves = tuple(
        {
            "name": " ".join(str(m.get("name", "")).split()),
            "what": " ".join(str(m.get("what", "")).split()),
            "done_when": " ".join(str(m.get("done_when", "")).split()),
        }
        for m in (d.get("moves") or [])
    )
    for m in moves:
        if not (m["name"] and m["what"] and m["done_when"]):
            raise CatalogueError(f"phase {i}: every move needs a name, a what and a done_when")
    q = d.get("quote") or {}
    quote = {
        "text": " ".join(str(q.get("text", "")).split()),
        "source": " ".join(str(q.get("source", "")).split()),
        "publisher": " ".join(str(q.get("publisher", "")).split()),
        # Only where the source can be linked legitimately. Some cannot.
        "url": str(q.get("url", "")).strip(),
    } if q else {}
    if quote and not (quote["text"] and quote["source"]):
        # An unattributed quotation is worse than none on a page that sells
        # being able to say where a claim came from.
        raise CatalogueError(f"phase {i}: a quote needs both text and source")

    o = d.get("outcome") or {}
    outcome = {
        "artefact": " ".join(str(o.get("artefact", "")).split()),
        "what": " ".join(str(o.get("what", "")).split()),
        "not_this": " ".join(str(o.get("not_this", "")).split()),
        # One sentence stating what the phase is really about. Optional, and set
        # apart in the rendering rather than trailing a paragraph.
        "principle": " ".join(str(o.get("principle", "")).split()),
    } if o else {}
    if outcome and not (outcome["artefact"] and outcome["what"]):
        raise CatalogueError(f"phase {i}: an outcome needs both an artefact and a what")

    return Phase(
        index=i,
        name=str(name),
        becomes_possible=" ".join(str(d.get("becomes_possible", "")).split()),
        exit_condition=" ".join(str(d.get("exit_condition", "")).split()),
        skipping_costs=" ".join(str(d.get("skipping_costs", "")).split()),
        short=str(d.get("short", name)),
        slug=str(d.get("slug", "")),
        you_are_here_if=tuple(" ".join(str(x).split()) for x in (d.get("you_are_here_if") or [])),
        mistake=" ".join(str(d.get("mistake", "")).split()),
        moves=moves,
        quote=quote,
        outcome=outcome,
    )


def _hypothesis(d: Dict, i: int) -> Hypothesis:
    try:
        hid = d["id"]
        name = d["name"]
    except (KeyError, TypeError) as e:
        raise CatalogueError(f"hypothesis {i}: missing {e}") from e
    layer = d.get("layer", "upstream")
    domain = d.get("domain", "organisational")
    if layer not in LAYERS:
        raise CatalogueError(f"{hid}: layer must be one of {sorted(LAYERS)}")
    if domain not in DOMAINS:
        raise CatalogueError(f"{hid}: domain must be one of {sorted(DOMAINS)}")
    return Hypothesis(
        id=_require_str_id(hid, f"hypothesis {i}"),
        name=str(name),
        summary=str(d.get("summary", "")),
        prior=float(d.get("prior", 1.0)),
        layer=layer,
        domain=domain,
        consequence=str(d.get("consequence", "")),
        first_move=str(d.get("first_move", "")),
        phase=int(d.get("phase", 0)),
    )


def _require_str_id(value, where: str) -> str:
    """YAML 1.1 turns a bare `no`, `yes`, `on` or `off` into a boolean, which
    would silently become the string "False" and then never match an answer.
    Caught at load with an actionable message rather than debugged at runtime.
    """
    if isinstance(value, bool):
        raise CatalogueError(
            f"{where}: id parsed as a boolean. Quote it in the YAML, e.g. id: \"no\""
        )
    if not isinstance(value, str) or not value:
        raise CatalogueError(f"{where}: id must be a non empty string, got {value!r}")
    return value


def _evidence(d: Dict, hids: set, i: int) -> Evidence:
    try:
        eid = d["id"]
        prompt = d["prompt"]
        states_raw = d["states"]
    except (KeyError, TypeError) as e:
        raise CatalogueError(f"evidence {i}: missing {e}") from e

    kind = d.get("kind", "diagnostic")
    if kind not in KINDS:
        raise CatalogueError(f"{eid}: kind must be one of {sorted(KINDS)}")

    states: List[State] = []
    for s in states_raw:
        lr = {str(k): float(v) for k, v in (s.get("lr") or {}).items()}
        unknown_h = set(lr) - hids
        if unknown_h:
            raise CatalogueError(f"{eid}.{s.get('id')}: unknown hypothesis {sorted(unknown_h)}")
        if any(v <= 0 for v in lr.values()):
            raise CatalogueError(f"{eid}.{s.get('id')}: likelihood ratios must be positive")
        states.append(
            State(
                id=_require_str_id(s.get("id"), f"{eid} state"),
                label=str(s.get("label", s["id"])),
                lr=lr,
                unknown=bool(s.get("unknown", False)),
            )
        )
    if len(states) < 2:
        raise CatalogueError(f"{eid}: needs at least two states")
    if len({s.id for s in states}) != len(states):
        raise CatalogueError(f"{eid}: duplicate state id")

    if kind == "diagnostic":
        # Heuer step four: an item on which every answer says the same thing
        # about every hypothesis has no diagnostic value and does not belong in
        # the matrix. Reject it at load rather than spending a question on it.
        if not any(s.lr for s in states if not s.unknown):
            raise CatalogueError(f"{eid}: diagnostic item discriminates nothing")
    else:
        if not d.get("valuation_slot"):
            raise CatalogueError(f"{eid}: valuation item needs a valuation_slot")

    return Evidence(
        id=_require_str_id(eid, f"evidence {i}"),
        prompt=str(prompt),
        states=tuple(states),
        kind=kind,
        valuation_slot=d.get("valuation_slot"),
        note=str(d.get("note", "")),
    )
