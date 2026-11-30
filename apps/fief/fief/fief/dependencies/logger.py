from fastapi import Depends

from fief import models
from fief.dependencies.admin_api_key import get_optional_admin_api_key
from fief.dependencies.admin_session import get_optional_admin_session_token
from fief.logger import AuditLogger, logger


async def get_audit_logger(
    admin_session_token: models.AdminSessionToken | None = Depends(
        get_optional_admin_session_token
    ),
    admin_api_key: models.AdminAPIKey | None = Depends(get_optional_admin_api_key),
) -> AuditLogger:
    admin_user_id = None
    admin_api_key_id = None
    if admin_session_token is not None:
        admin_user_id = admin_session_token.user_id
    if admin_api_key is not None:
        admin_api_key_id = admin_api_key.id
    return AuditLogger(
        logger, admin_user_id=admin_user_id, admin_api_key_id=admin_api_key_id
    )