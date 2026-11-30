from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from app.schemas import PositionUpdate


class PositionSlider:
    def __init__(self) -> None:
        self._value: float = 0.0
        self._listeners: list[Callable[[PositionUpdate], None]] = []

    @property
    def value(self) -> float:
        return self._value

    def subscribe(self, listener: Callable[[PositionUpdate], None]) -> None:
        self._listeners.append(listener)

    def set_position(self, x: float) -> None:
        self._value = x
        event = PositionUpdate(new_x=x, timestamp=datetime.now(timezone.utc))
        for listener in self._listeners:
            listener(event)