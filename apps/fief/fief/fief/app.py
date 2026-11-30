from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import Depends, FastAPI, status
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import text

from fief.db import AsyncSession
from fief.dependencies.main_db import get_main_async_session


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    yield


app = FastAPI(lifespan=lifespan, openapi_url=None)


@app.get("/admin")
async def get_admin() -> RedirectResponse:
    return RedirectResponse(url="/admin/", status_code=status.HTTP_308_PERMANENT_REDIRECT)


@app.get("/healthz")
async def healthz(session: AsyncSession = Depends(get_main_async_session)) -> Response:
    await session.execute(text("SELECT 1"))
    return Response(status_code=status.HTTP_200_OK)


__all__ = ["app"]