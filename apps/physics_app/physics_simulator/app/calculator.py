from __future__ import annotations


class VelocityCalculator:
    def __init__(self) -> None:
        self._last_x: float | None = None

    def calculate(self, x: float, dt: float) -> float:
        if dt <= 0:
            raise ValueError(f"dt must be positive, got {dt}")
        if self._last_x is None:
            self._last_x = x
            return 0.0
        velocity = (x - self._last_x) / dt
        self._last_x = x
        return velocity