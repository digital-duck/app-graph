import hashlib
import hmac
import secrets

from fief.settings import settings


def get_token_hash(
    token: str, *, secret: str = settings.secret.get_secret_value()
) -> str:
    return hmac.new(
        secret.encode("utf-8"), token.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def generate_token(
    *, secret: str = settings.secret.get_secret_value()
) -> tuple[str, str]:
    token = secrets.token_urlsafe()
    return token, get_token_hash(token, secret=secret)