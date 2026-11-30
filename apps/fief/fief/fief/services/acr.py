from enum import StrEnum


class ACR(StrEnum):
    LEVEL_ZERO = "0"
    LEVEL_ONE = "1"

    def _index(self) -> int:
        return list(ACR).index(self)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, ACR):
            return NotImplemented
        return self._index() < other._index()

    def __le__(self, other: object) -> bool:
        if not isinstance(other, ACR):
            return NotImplemented
        return self._index() <= other._index()

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, ACR):
            return NotImplemented
        return self._index() > other._index()

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, ACR):
            return NotImplemented
        return self._index() >= other._index()