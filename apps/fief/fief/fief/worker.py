import sentry_dramatiq
import sentry_sdk
from sentry_sdk.integrations.redis import RedisIntegration

import fief.tasks
from fief import __version__
from fief.logger import init_logger, logger
from fief.settings import settings

sentry_sdk.init(
    dsn=settings.sentry_dsn_worker,
    environment=settings.environment.value,
    release=__version__,
    integrations=[sentry_dramatiq.DramatiqIntegration(), RedisIntegration()],
)

init_logger()

logger.info("Fief Worker started", version=__version__)

tasks = fief.tasks

__all__ = ["tasks"]