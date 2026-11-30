import base64
import hashlib
import secrets


def get_code_verifier_hash(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)[:-1].decode("utf-8")


def verify_code_verifier(verifier: str, challenge: str, method: str) -> bool:
    if method == "plain":
        return secrets.compare_digest(verifier, challenge)
    if method == "S256":
        return secrets.compare_digest(get_code_verifier_hash(verifier), challenge)
    return False