import re
from typing import Any

from fastapi.middleware.cors import CORSMiddleware
from starlette.types import Receive, Scope, Send


class CORSMiddlewarePath(CORSMiddleware):
    def __init__(self, *args: Any, path_regex: str, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.path_regex = re.compile(path_regex)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or self.path_regex.match(scope["path"]) is None:
            await self.app(scope, receive, send)
            return

        await super().__call__(scope, receive, send)