import asyncio

from fief_client import FiefAsync
from uvicorn import Server

from fief.logger import logger
from fief.settings import settings


def _is_uvicorn_ssl() -> bool:
    """
    Dirty hack to know if we are running Uvicorn with SSL, by retrieving
    the running server from the pending asyncio tasks.
    """
    try:
        tasks = asyncio.all_tasks()
    except RuntimeError:
        return False

    for task in tasks:
        frame = getattr(task.get_coro(), "cr_frame", None)
        if frame is None:
            continue
        server = frame.f_locals.get("self")
        if isinstance(server, Server):
            return server.config.is_ssl

    return False


_is_ssl = _is_uvicorn_ssl()
_scheme = "https" if _is_ssl else "http"
logger.debug(f"Uvicorn server is running {'with' if _is_ssl else 'without'} SSL")

fief = FiefAsync(
    f"{_scheme}://localhost:{settings.port}",
    settings.fief_client_id,
    settings.fief_client_secret,
    encryption_key=settings.fief_encryption_key,
    host=settings.fief_domain,
    # The server calls itself on localhost, which its certificate does not cover.
    verify=False,
)


async def get_fief() -> FiefAsync:
    return fief