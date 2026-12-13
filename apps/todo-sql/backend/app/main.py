from __future__ import annotations

import os
import sqlite3
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .activity_routes import router as activity_router
from .auth_routes import router as auth_router
from .comment_routes import router as comment_router
from .config import FRONTEND_VITE_PORT
from .contact_routes import router as contact_router
from .database import connect, init_db
from .link_routes import router as link_router
from .milestone_routes import router as milestone_router
from .note_routes import router as note_router
from .project_routes import router as project_router
from .report_routes import router as report_router
from .search_routes import router as search_router
from .task_routes import overview as task_overview_router
from .task_routes import router as task_router
from .transfer_routes import router as transfer_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    init_db()
    yield


def _allowed_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "")
    origins = [entry.strip() for entry in raw.split(",") if entry.strip()]
    if origins:
        return origins
    return [f"http://localhost:{FRONTEND_VITE_PORT}"]


app = FastAPI(title="Project Manager API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    try:
        connection = connect()
        try:
            connection.execute("SELECT 1")
        finally:
            connection.close()
    except sqlite3.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {"status": "ok"}


app.include_router(auth_router)
app.include_router(project_router)
app.include_router(task_router)
app.include_router(task_overview_router)
app.include_router(milestone_router)
app.include_router(search_router)
app.include_router(report_router)
app.include_router(note_router)
app.include_router(comment_router)
app.include_router(activity_router)
app.include_router(contact_router)
app.include_router(link_router)
app.include_router(transfer_router)