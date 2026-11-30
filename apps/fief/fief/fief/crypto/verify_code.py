import hashlib
import hmac
import secrets
import string

from fief.settings import settings


def get_verify_code_hash(
    code: str, *, secret: str = settings.secret.get_secret_value()
) -> str:
    return hmac.new(
        secret.encode("utf-8"), code.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def generate_verify_code(
    *,
    length: int = settings.email_verification_code_length,
    secret: str = settings.secret.get_secret_value(),
) -> tuple[str, str]:
    code = "".join(
        secrets.choice(string.ascii_uppercase + string.digits) for _ in range(length)
    )
    return code, get_verify_code_hash(code, secret=secret)