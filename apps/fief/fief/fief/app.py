# Unverified: the current module source was not provided and the contract is a TODO.
# The fief.apps and fief.lifespan imports and the mount paths are assumptions.
# The locale and hybrid-flow failures may originate in the auth app, not in this module.
import redis.exceptions
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from fief.apps import api_app, auth_app, dashboard_app
from fief.db import AsyncSession
from fief.dependencies.db import get_main_async_session
from fief.errors import APIErrorCode
from fief.lifespan import lifespan
from fief.middlewares.x_forwarded_host import XForwardedHostMiddleware
from fief.tasks.base import redis_broker

app = FastAPI(lifespan=lifespan, openapi_url=None)
app.add_middleware(XForwardedHostMiddleware)
app.add_middleware(ProxyHeadersMiddleware)


@app.get("/admin")
async def get_admin():
    return RedirectResponse(
        url="/admin/", status_code=status.HTTP_301_MOVED_PERMANENTLY
    )


@app.get("/healthz")
async def healthz(session: AsyncSession = Depends(get_main_async_session)):
    try:
        await session.execute(select(1))
    except ConnectionRefusedError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=APIErrorCode.SERVER_DATABASE_NOT_AVAILABLE,
        ) from e

    try:
        redis_broker.client.ping()
    except redis.exceptions.ConnectionError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=APIErrorCode.SERVER_REDIS_NOT_AVAILABLE,
        ) from e


app.mount("/admin/api", api_app)
app.mount("/admin", dashboard_app)
app.mount("/", auth_app)

__all__ = ["app"]