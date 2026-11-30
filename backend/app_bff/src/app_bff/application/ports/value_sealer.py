from typing import Protocol

from app_bff.domain.sealed_value import SealedValue


class ValueSealer(Protocol):
    def seal(self, plaintext: bytes, associated_data: bytes) -> SealedValue: ...

    def unseal(self, sealed: SealedValue, associated_data: bytes) -> bytes: ...
