"""Run the todo backend (apps/todo/backend) for the mobile app.

The phone app needs no CORS settings; the browser preview (port 8081) does, so
this adds that origin without editing the generated backend. The database,
todos.db, is created in the folder this is started from.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "todo" / "backend"))

from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from app.main import app  # noqa: E402

app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:8081"], allow_methods=["*"], allow_headers=["*"])
