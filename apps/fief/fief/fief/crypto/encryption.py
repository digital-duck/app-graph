import binascii

from cryptography.fernet import Fernet
from sqlalchemy import Text
from sqlalchemy_utils.types.encrypted.encrypted_type import (
    FernetEngine as BaseFernetEngine,
)
from sqlalchemy_utils.types.encrypted.encrypted_type import (
    StringEncryptedType as BaseStringEncryptedType,
)


class StringEncryptedType(BaseStringEncryptedType):
    impl = Text
    cache_ok = True


def generate_key() -> bytes:
    return Fernet.generate_key()


def is_valid_key(key: bytes) -> bool:
    try:
        Fernet(key)
    except binascii.Error:
        return False
    return True


class FernetEngine(BaseFernetEngine):
    def _update_key(self, key):  # type: ignore[no-untyped-def]
        return self._initialize_engine(key)

    def _initialize_engine(self, parent_class_key):  # type: ignore[no-untyped-def]
        self.secret_key = parent_class_key
        self.fernet = Fernet(self.secret_key)