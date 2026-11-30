from __future__ import annotations

from datetime import datetime

from app.calculator import VelocityCalculator
from app.schemas import PositionUpdate


class VelocityGraph:
    def __init__(self, calculator: VelocityCalculator, dt: float = 1.0) -> None:
        self._calculator = calculator
        self._dt = dt
        self.history: list[tuple[datetime, float]] = []

    def redraw_curve(self, event: PositionUpdate) -> None:
        velocity = self._calculator.calculate(event.new_x, self._dt)
        self.history.append((event.timestamp, velocity))