from fastapi import Depends, FastAPI, Request
from starlette.middleware import Middleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.responses import Response
from starlette.staticfiles import StaticFiles

from fief.apps.dashboard.dependencies import BaseContext, get_base_context
from fief.apps.dashboard.exception_handlers import exception_handlers
from fief.apps.dashboard.routers import (
    api_keys,
    auth,
    clients,
    email_templates,
    oauth_providers,
    permissions,
    roles,
    tenants,
    themes,
    user_fields,
    users,
    webhooks,
)
from fief.dependencies.admin_authentication import is_authenticated_admin_session
from fief.middlewares.csrf import CSRFCookieSetterMiddleware
from fief.middlewares.security_headers import SecurityHeadersMiddleware
from fief.paths import STATIC_DIRECTORY
from fief.settings import settings
from fief.templates import templates

__all__ = ["app"]

app = FastAPI(
    title="Fief Administration Dashboard",
    openapi_url=None,
    middleware=[
        Middleware(SecurityHeadersMiddleware),
        Middleware(CSRFCookieSetterMiddleware),
        Middleware(GZipMiddleware),
        Middleware(
            SessionMiddleware,
            secret_key=settings.secret.get_secret_value(),
            session_cookie=settings.session_data_cookie_name,
            max_age=settings.session_data_cookie_lifetime_seconds,
            https_only=settings.session_data_cookie_secure,
        ),
    ],
)


@app.get(
    "/",
    name="dashboard:index",
    dependencies=[Depends(is_authenticated_admin_session)],
)
async def index(
    request: Request, context: BaseContext = Depends(get_base_context)
) -> Response:
    return templates.TemplateResponse(request, "admin/index.html", {**context})


app.include_router(
    permissions.router, prefix="/access-control/permissions"
)
app.include_router(roles.router, prefix="/access-control/roles")
app.include_router(api_keys.router, prefix="/api-keys")
app.include_router(auth.router, prefix="/auth")
app.include_router(clients.router, prefix="/clients")
app.include_router(
    email_templates.router, prefix="/customization/email-templates"
)
app.include_router(themes.router, prefix="/customization/themes")
app.include_router(oauth_providers.router, prefix="/oauth-providers")
app.include_router(tenants.router, prefix="/tenants")
app.include_router(user_fields.router, prefix="/user-fields")
app.include_router(users.router, prefix="/users")
app.include_router(webhooks.router, prefix="/webhooks")

app.mount(
    "/static", StaticFiles(directory=STATIC_DIRECTORY), name="dashboard:static"
)

for exception_class, handler in exception_handlers.items():
    app.add_exception_handler(exception_class, handler)