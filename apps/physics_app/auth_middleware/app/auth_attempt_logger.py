from __future__ import annotations

from datetime import datetime


class AuthAttemptLogger:
    def __init__(self) -> None:
        self.log: list[tuple[str, bool, datetime]] = []

    def log_attempt(self, user_id: str, success: bool, ts: datetime) -> None:
        self.log.append((user_id, success, ts))