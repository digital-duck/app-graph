from __future__ import annotations

from app.schemas import PositionUpdate


class AuditLogger:
    def __init__(self) -> None:
        self.log: list[PositionUpdate] = []

    def log_position_change(self, event: PositionUpdate) -> None:
        self.log.append(event)