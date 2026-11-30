import base64
import hashlib
import json
from datetime import datetime

from jwcrypto import jwk, jwt

from fief.models import Client, User
from fief.services.acr import ACR


def get_validation_hash(value: str) -> str:
    hasher = hashlib.sha256()
    hasher.update(value.encode("utf-8"))
    hash = hasher.digest()
    half_hash = hash[: len(hash) // 2]
    base64_hash = base64.urlsafe_b64encode(half_hash)
    return base64_hash[:-2].decode("utf-8")


def generate_id_token(
    signing_key: jwk.JWK,
    host: str,
    client: Client,
    authenticated_at: datetime,
    acr: ACR,
    user: User,
    lifetime_seconds: int,
    *,
    nonce: str | None = None,
    c_hash: str | None = None,
    access_token: str | None = None,
    encryption_key: jwk.JWK | None = None,
) -> str:
    iat = int(datetime.now().timestamp())
    exp = iat + lifetime_seconds

    claims: dict[str, object] = {
        **user.get_claims(),
        "iss": host,
        "aud": [client.client_id],
        "exp": exp,
        "iat": iat,
        "auth_time": int(authenticated_at.timestamp()),
        "acr": str(acr),
        "azp": client.client_id,
    }

    if nonce is not None:
        claims["nonce"] = nonce

    if c_hash is not None:
        claims["c_hash"] = c_hash

    if access_token is not None:
        claims["at_hash"] = get_validation_hash(access_token)

    token = jwt.JWT(
        header={"alg": "RS256", "kid": signing_key["kid"]},
        claims=claims,
    )
    token.make_signed_token(signing_key)

    if encryption_key is None:
        return token.serialize()

    encrypted_token = jwt.JWT(
        header={
            "alg": "RSA-OAEP-256",
            "enc": "A256CBC-HS512",
            "kid": encryption_key["kid"],
        },
        claims=token.serialize(),
    )
    encrypted_token.make_encrypted_token(encryption_key)
    return encrypted_token.serialize()