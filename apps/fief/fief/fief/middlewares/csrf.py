from http.cookies import SimpleCookie

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from fief.settings import settings

CSRF_ATTRIBUTE_NAME = "csrftoken"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}


class CSRFCookieSetterMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message: Message) -> None:
            await self.send(message, send, scope)

        await self.app(scope, receive, send_wrapper)

    async def send(self, message: Message, send: Send, scope: Scope) -> None:
        if message["type"] == "http.response.start":
            csrftoken = scope.get(CSRF_ATTRIBUTE_NAME)
            if csrftoken:
                cookie: SimpleCookie = SimpleCookie()
                cookie[settings.csrf_cookie_name] = csrftoken
                cookie[settings.csrf_cookie_name]["secure"] = settings.csrf_cookie_secure
                cookie[settings.csrf_cookie_name]["httponly"] = True
                headers = list(message.get("headers", []))
                headers.append(
                    (b"set-cookie", cookie.output(header="").strip().encode("latin-1"))
                )
                message["headers"] = headers

        await send(message)