from typing import Self

import zxcvbn_rs_py

from fief.locale import gettext_lazy as _

MAX_PASSWORD_LENGTH = 128


class PasswordValidation:
    def __init__(self, valid: bool, score: int, messages: list[str]) -> None:
        self.valid = valid
        self.score = score
        self.messages = messages or []

    @classmethod
    def validate(cls, password: str, *, min_length: int, min_score: int) -> Self:
        if len(password) < min_length:
            return cls(
                False,
                0,
                [_("Password must be at least %(min)d characters long.", min=min_length)],
            )

        if len(password) > MAX_PASSWORD_LENGTH:
            return cls(
                False,
                0,
                [
                    _(
                        "Password must be at most %(max)d characters long.",
                        max=MAX_PASSWORD_LENGTH,
                    )
                ],
            )

        score = zxcvbn_rs_py.zxcvbn(password[:MAX_PASSWORD_LENGTH]).score
        if score < min_score:
            return cls(False, score, [_("Password is not strong enough.")])

        return cls(True, score, [])