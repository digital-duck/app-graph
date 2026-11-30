from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class TokenPayload:
    claims: dict[str, Any]
    expires_at: datetime