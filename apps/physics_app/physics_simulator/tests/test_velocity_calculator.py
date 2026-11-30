from __future__ import annotations

import pytest

from app.calculator import VelocityCalculator


def test_first_call_returns_zero():
    calc = VelocityCalculator()
    assert calc.calculate(10.0, 2.0) == 0.0


def test_second_call_returns_delta_over_dt():
    calc = VelocityCalculator()
    calc.calculate(4.0, 2.0)
    assert calc.calculate(10.0, 2.0) == 3.0


def test_zero_dt_raises_value_error():
    calc = VelocityCalculator()
    with pytest.raises(ValueError):
        calc.calculate(1.0, 0.0)


def test_negative_dt_raises_value_error():
    calc = VelocityCalculator()
    with pytest.raises(ValueError):
        calc.calculate(1.0, -1.0)
