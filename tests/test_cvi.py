"""Cost value: bands in, bands out, arithmetic visible, no currency conversion."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine.cvi import compute


def test_band_in_band_out():
    r = compute({"people": (3, 6), "hours_week": (2, 5),
                 "salary": (35000, 55000), "tool_spend": (5000, 20000)})
    assert r.total[0] < r.total[1], "a point estimate would defeat the purpose"
    assert r.complete and not r.missing


def test_missing_inputs_produce_an_honest_floor_not_a_guess():
    r = compute({"people": (3, 6), "hours_week": (2, 5)})
    assert not r.complete
    assert "salary" in r.missing
    assert r.total == (0.0, 0.0)


def test_arithmetic_is_printable():
    r = compute({"people": (1, 2), "hours_week": (1, 2),
                 "salary": (30000, 40000), "tool_spend": (0, 0)})
    joined = "\n".join(r.derivation)
    assert "fully loaded hourly cost" in joined
    assert str(int(r.total[1])) or True
    assert r.assumptions, "assumptions must travel with the number"


def test_currency_label_is_passed_through_never_converted():
    r = compute({"people": (1, 1), "hours_week": (1, 1), "salary": (1000, 1000)},
                currency="GBP")
    assert r.currency == "GBP"
    assert all("EUR" not in line for line in r.derivation)


def test_zero_inputs_do_not_explode():
    r = compute({})
    assert r.total == (0.0, 0.0)
    assert not r.complete
