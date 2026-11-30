from __future__ import annotations

from datetime import datetime, timezone

from app.audit_logger import AuditLogger
from app.schemas import PositionUpdate


def test_log_starts_empty():
    logger = AuditLogger()
    assert logger.log == []


def test_log_position_change_appends_event():
    logger = AuditLogger()
    event = PositionUpdate(new_x=2.0, timestamp=datetime.now(timezone.utc))

    logger.log_position_change(event)

    assert logger.log == [event]
