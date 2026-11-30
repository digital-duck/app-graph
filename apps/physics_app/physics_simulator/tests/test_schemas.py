from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from app.schemas import PositionUpdate


def test_position_update_is_frozen():
    event = PositionUpdate(new_x=1.0, timestamp=datetime.now(timezone.utc))
    with pytest.raises(FrozenInstanceError):
        event.new_x = 2.0
