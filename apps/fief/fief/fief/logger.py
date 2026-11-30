import json
import logging
import sys
import uuid
from datetime import timezone
from typing import TYPE_CHECKING, Literal

from loguru import logger
from pydantic import UUID4

from fief.models import AuditLogMessage
from fief.models.generics import UUIDModel
from fief.settings import settings

if TYPE_CHECKING:
    from dramatiq import Actor
    from dramatiq.message import Message
    from loguru import Logger, Record

LOG_LEVEL = settings.log_level


def stdout_format(record: "Record") -> str:
    record["extra"]["extra_json"] = json.dumps(record["extra"])
    return (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level> - {extra[extra_json]}"
        "\n{exception}"
    )


class AuditLogger:
    def __init__(
        self,
        logger: "Logger",
        *,
        admin_user_id: UUID4 | None = None,
        admin_api_key_id: UUID4 | None = None,
    ) -> None:
        self.logger = logger.bind(audit=True)
        self.admin_user_id = admin_user_id
        self.admin_api_key_id = admin_api_key_id

    def __call__(
        self,
        message: AuditLogMessage,
        *,
        level="INFO",
        subject_user_id: uuid.UUID | None = None,
        **kwargs,
    ) -> None:
        self.logger.log(
            level,
            message,
            subject_user_id=subject_user_id,
            admin_user_id=self.admin_user_id,
            admin_api_key_id=self.admin_api_key_id,
            **kwargs,
        )

    def log_object_write(
        self,
        operation: Literal[
            AuditLogMessage.OBJECT_CREATED,
            AuditLogMessage.OBJECT_UPDATED,
            AuditLogMessage.OBJECT_DELETED,
        ],
        object: UUIDModel,
        subject_user_id: uuid.UUID | None = None,
        **kwargs,
    ) -> None:
        self(
            operation,
            subject_user_id=subject_user_id,
            object_id=str(object.id),
            object_class=type(object).__name__,
            **kwargs,
        )


class AuditLogSink:
    class Encoder(json.JSONEncoder):
        def default(self, o):
            if isinstance(o, uuid.UUID):
                return str(o)
            return super().default(o)

    def __init__(self, task: "Actor") -> None:
        self.task = task

    async def __call__(self, message: "Message"):
        record = message.record
        self.task.send(
            json.dumps(
                {
                    "time": record["time"].astimezone(timezone.utc).isoformat(),
                    "level": record["level"].name,
                    "message": record["message"],
                    "extra": record["extra"],
                },
                cls=AuditLogSink.Encoder,
            )
        )


class InterceptHandler(logging.Handler):
    def emit(self, record):
        try:
            level: str | int = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame = sys._getframe(6)
        depth = 6
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def init_logger():
    from fief.tasks import write_audit_log

    logger.remove()
    logger.add(
        sys.stdout,
        level=LOG_LEVEL,
        format=stdout_format,
        filter=lambda record: "audit" not in record["extra"],
    )
    logger.add(
        AuditLogSink(write_audit_log),
        level=LOG_LEVEL,
        filter=lambda record: record["extra"].get("audit") is True,
    )

    logging.basicConfig(handlers=[InterceptHandler()], level=LOG_LEVEL, force=True)

    for name in ("uvicorn", "uvicorn.error"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.setLevel(LOG_LEVEL)
        uvicorn_logger.handlers = []

    access_logger = logging.getLogger("uvicorn.access")
    access_logger.setLevel(LOG_LEVEL)
    access_logger.handlers = [InterceptHandler()]


__all__ = ["init_logger", "logger"]