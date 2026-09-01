"""Domain types for the ACH engine.

The engine knows nothing about AI readiness, or about any other subject. It is
handed a catalogue of competing hypotheses and evidence items and returns a
ranked posterior. Readiness is the first payload; the same engine serves
architecture forensics or due diligence by swapping the catalogue.

Vocabulary follows Heuer, Psychology of Intelligence Analysis (CSI, 1999) ch. 8:
hypotheses are mutually competing explanations, evidence is diagnostic only to
the extent that it discriminates between them, and evidence consistent with
every hypothesis carries no information and is discarded.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Mapping, Optional, Sequence, Tuple

# Weights are likelihood ratios against a neutral 1.0. Authoring only the cells
# that genuinely discriminate keeps a catalogue writable by a human: a blank
# cell means "this answer says nothing about that hypothesis", which is the
# common case and is exactly Heuer's step four.
NEUTRAL = 1.0


@dataclass(frozen=True)
class State:
    """One discrete answer a piece of evidence can take."""

    id: str
    label: str
    # hypothesis_id -> likelihood ratio. Missing means neutral.
    lr: Mapping[str, float] = field(default_factory=dict)
    # An explicit "I do not know". Recorded, but never moves the posterior:
    # not knowing is a finding about the company, not evidence for a cause.
    unknown: bool = False


@dataclass(frozen=True)
class Evidence:
    """A question, and what each possible answer would imply."""

    id: str
    prompt: str          # canonical wording; the model rephrases, never invents
    states: Tuple[State, ...]
    kind: str = "diagnostic"   # diagnostic | valuation
    # Valuation items feed the cost model rather than the posterior.
    valuation_slot: Optional[str] = None
    note: str = ""

    def state(self, state_id: str) -> State:
        for s in self.states:
            if s.id == state_id:
                return s
        raise KeyError(f"{self.id} has no state {state_id!r}")


@dataclass(frozen=True)
class Hypothesis:
    """One competing root cause."""

    id: str
    name: str
    summary: str
    prior: float
    # Quadrant coordinates. The report renders these; the engine ignores them.
    layer: str = "upstream"        # upstream (cause) | downstream (symptom)
    domain: str = "organisational" # organisational | technical
    # Which roadmap phase this cause belongs to. Phases are totally ordered and
    # ARE the precedence relation between causes, so there is no separate graph.
    phase: int = 0
    consequence: str = ""          # what tends to travel with it
    first_move: str = ""           # the one thing to do about it


@dataclass(frozen=True)
class Phase:
    """One rung of the published roadmap. Generic, identical for every company."""

    index: int
    name: str
    becomes_possible: str
    exit_condition: str
    skipping_costs: str
    # Published roadmap copy. Lives here so the diagnostic, the PDF and the
    # website pages all read one definition and cannot drift apart.
    short: str = ""
    slug: str = ""
    you_are_here_if: Tuple[str, ...] = ()
    mistake: str = ""
    moves: Tuple[Dict[str, str], ...] = ()
    # Optional pull quote. Available to any phase; nothing is special cased.
    quote: Dict[str, str] = field(default_factory=dict)
    # The concrete artefact the phase produces. A phase whose outcome cannot be
    # named is a phase nobody can tell they have finished.
    outcome: Dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Catalogue:
    id: str
    version: str
    title: str
    hypotheses: Tuple[Hypothesis, ...]
    evidence: Tuple[Evidence, ...]
    phases: Tuple[Phase, ...] = ()
    # Interview budget. Reached, the loop stops whatever the posterior says.
    max_questions: int = 14
    min_questions: int = 6
    # Stop early once one hypothesis is this likely, but never before min.
    confidence_stop: float = 0.55
    # Stop when the best remaining question would move the posterior less than
    # this many bits. Prevents asking questions for the sake of the budget.
    min_information_gain: float = 0.02

    def hypothesis(self, hid: str) -> Hypothesis:
        for h in self.hypotheses:
            if h.id == hid:
                return h
        raise KeyError(hid)

    def item(self, eid: str) -> Evidence:
        for e in self.evidence:
            if e.id == eid:
                return e
        raise KeyError(eid)

    @property
    def diagnostic(self) -> Tuple[Evidence, ...]:
        return tuple(e for e in self.evidence if e.kind == "diagnostic")

    @property
    def valuation(self) -> Tuple[Evidence, ...]:
        return tuple(e for e in self.evidence if e.kind == "valuation")


@dataclass(frozen=True)
class Observation:
    """One answered question. The observation log is the whole session state:
    the posterior is a pure function of it, so replay is exact and a session
    resumes from any point."""

    evidence_id: str
    state_id: str
    # Verbatim answer, kept for the report and for later calibration.
    raw: str = ""


Posterior = Dict[str, float]
