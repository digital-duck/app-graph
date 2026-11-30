from collections.abc import AsyncGenerator
import contextlib
from typing import Any, TypedDict

from fastapi import Depends, FastAPI
from fastapi.responses import RedirectResponse
from sqlalchemy import text

from fief.apps.admin.app import app as admin_app
from fief.apps.auth.app import app as auth_app
from fief.db import AsyncSession
from fief.db.main import main_async_session_maker
from fief.dependencies.db import get_main_async_session
from fief.middlewares.x_forwarded_host import XForwardedHostMiddleware
from fief.settings import settings


class AppState(TypedDict):
    main_async_session_maker: Any


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[AppState, None]:
    yield {"main_async_session_maker": main_async_session_maker}


app = FastAPI(lifespan=lifespan, openapi_url=None)
app.add_middleware(
    XForwardedHostMiddleware, trusted_hosts=settings.forwarded_allow_ips
)


@app.get("/admin")
async def get_admin() -> RedirectResponse:
    return RedirectResponse(url="/admin/", status_code=307)


@app.get("/healthz")
async def healthz(
    session: AsyncSession = Depends(get_main_async_session),
) -> dict[str, str]:
    await session.execute(text("SELECT 1"))
    return {"status": "ok"}


app.mount("/admin", admin_app)
app.mount("/", auth_app)

__all__ = ["app"]