from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from app.schemas import TokenPayload


def test_frozen_dataclass():
    payload = TokenPayload(claims={"sub": "user1"}, expires_at=datetime.now(timezone.utc))
    with pytest.raises(FrozenInstanceError):
        payload.claims = {}


def test_claims_has_no_exp_key():
    payload = TokenPayload(claims={"sub": "user1"}, expires_at=datetime.now(timezone.utc))
    assert "exp" not in payload.claims


def test_expires_at_is_timezone_aware():
    payload = TokenPayload(claims={}, expires_at=datetime.now(timezone.utc))
    assert payload.expires_at.tzinfo is not None
