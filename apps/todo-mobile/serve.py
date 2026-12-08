"""Run a todo backend for the mobile app (default apps/todo/backend).

Environment:
  TODO_BACKEND_DIR  folder holding the `app` package to serve, absolute or relative to apps/
                    (default `todo/backend`; e.g. `todo-sql/backend`)
  CORS_ORIGINS      comma-separated browser origins to allow (default http://localhost:8081, the Expo web preview)

The phone app needs no CORS settings; the browser preview (port 8081) does, so
this adds that origin without editing the generated backend. The database,
todos.db, is created in the folder this is started from.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

APPS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str((APPS / os.environ.get("TODO_BACKEND_DIR", "todo/backend")).resolve()))

from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from app.main import app  # noqa: E402

ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:8081").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_methods=["*"], allow_headers=["*"])
