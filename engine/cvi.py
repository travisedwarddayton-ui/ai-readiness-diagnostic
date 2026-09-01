"""Cost Value of Information, inverted.

Laney's Infonomics (Routledge, 2018) sets out six information valuation models:
intrinsic, business and performance value, then cost, economic and market value.
Only cost value survives a free self reported interview, and only in its inverse
form. Rather than asking what the information is worth, which needs the client's
P&L, ask what is already being spent because it is defective. Headcount touching
the problem, hours a week lost, spend on tools bought to work around it. Those
are things a company can answer about itself.

Three rules this module exists to enforce:

1. **A band, never a point.** Every input is a range the client picks, so the
   output is a range by construction. There is no arithmetic path to a single
   confident figure, which is deliberate: a point estimate invites a fight, a
   band with visible inputs invites the client to correct the inputs.
2. **The arithmetic is printed.** `lines()` returns the derivation so the report
   can show its work. A number the reader can recompute is a number they argue
   with inside our framework.
3. **No currency conversion, ever.** The client answers in their own currency and
   the output is in that currency. There is no FX input anywhere in this module.

Every convention below is an ASSUMPTION with no external source. They are named
constants, surfaced in the output, and meant to be overridden per engagement
rather than silently absorbed into a total.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

Band = Tuple[float, float]

# ---- ASSUMPTIONS. Flagged in output; override per engagement. ----
WORKING_WEEKS = 46          # 52 less statutory holiday and annual leave
FULLTIME_HOURS_WEEK = 40
# Fully loaded cost as a multiple of gross salary: employer contributions plus
# overhead. Carried as a range so the uncertainty stays visible in the band.
LOADING_LOW, LOADING_HIGH = 1.25, 1.40

ASSUMPTIONS = [
    f"{WORKING_WEEKS} working weeks a year (52 less statutory holiday and leave)",
    f"{FULLTIME_HOURS_WEEK} hour full time week",
    f"fully loaded cost {LOADING_LOW} to {LOADING_HIGH} times gross salary",
]


@dataclass(frozen=True)
class CostValue:
    """What the defect is costing, as a band, with its derivation."""

    currency: str
    labour: Band
    tooling: Band
    total: Band
    derivation: List[str]
    assumptions: List[str]
    complete: bool          # False when an input was not supplied
    missing: List[str]

    def as_dict(self) -> Dict:
        return {
            "currency": self.currency,
            "labour_low": round(self.labour[0]),
            "labour_high": round(self.labour[1]),
            "tooling_low": round(self.tooling[0]),
            "tooling_high": round(self.tooling[1]),
            "total_low": round(self.total[0]),
            "total_high": round(self.total[1]),
            "derivation": self.derivation,
            "assumptions": self.assumptions,
            "complete": self.complete,
            "missing": self.missing,
        }


def _fmt(n: float) -> str:
    return f"{n:,.0f}"


def compute(
    slots: Dict[str, Optional[Band]],
    *,
    currency: str = "EUR",
    working_weeks: int = WORKING_WEEKS,
    fulltime_hours_week: int = FULLTIME_HOURS_WEEK,
    loading: Tuple[float, float] = (LOADING_LOW, LOADING_HIGH),
) -> CostValue:
    """Annual cost of the defect, from banded slots.

    Slots, each an inclusive (low, high) range or None if not answered:
      people        how many people deal with the problem
      hours_week    hours a week each loses to it
      salary        gross annual salary of one of those people
      tool_spend    annual spend on tools bought to work around it

    A missing slot contributes zero and is named in `missing`, so an incomplete
    interview produces an honest floor rather than a guess.
    """
    required = ("people", "hours_week", "salary")
    missing = [k for k in required if not slots.get(k)]
    complete = not missing and bool(slots.get("tool_spend"))

    people = slots.get("people") or (0.0, 0.0)
    hours = slots.get("hours_week") or (0.0, 0.0)
    salary = slots.get("salary") or (0.0, 0.0)
    tools = slots.get("tool_spend") or (0.0, 0.0)

    hours_per_year_ft = working_weeks * fulltime_hours_week
    hourly_low = (salary[0] / hours_per_year_ft) * loading[0] if hours_per_year_ft else 0.0
    hourly_high = (salary[1] / hours_per_year_ft) * loading[1] if hours_per_year_ft else 0.0

    labour_low = people[0] * hours[0] * working_weeks * hourly_low
    labour_high = people[1] * hours[1] * working_weeks * hourly_high

    total_low = labour_low + tools[0]
    total_high = labour_high + tools[1]

    derivation = [
        f"fully loaded hourly cost = gross salary / ({working_weeks} weeks x {fulltime_hours_week} h) x loading",
        f"  low  = {_fmt(salary[0])} / {hours_per_year_ft} x {loading[0]} = {currency} {hourly_low:,.2f} an hour",
        f"  high = {_fmt(salary[1])} / {hours_per_year_ft} x {loading[1]} = {currency} {hourly_high:,.2f} an hour",
        f"annual labour cost = people x hours a week x {working_weeks} weeks x hourly",
        f"  low  = {_fmt(people[0])} x {_fmt(hours[0])} x {working_weeks} x {hourly_low:,.2f} = {currency} {_fmt(labour_low)}",
        f"  high = {_fmt(people[1])} x {_fmt(hours[1])} x {working_weeks} x {hourly_high:,.2f} = {currency} {_fmt(labour_high)}",
        f"tools bought to work around it = {currency} {_fmt(tools[0])} to {_fmt(tools[1])} a year",
        f"total = {currency} {_fmt(total_low)} to {_fmt(total_high)} a year",
    ]

    return CostValue(
        currency=currency,
        labour=(labour_low, labour_high),
        tooling=(tools[0], tools[1]),
        total=(total_low, total_high),
        derivation=derivation,
        assumptions=list(ASSUMPTIONS),
        complete=complete,
        missing=missing,
    )
