from typing import Protocol

from jwt import PyJWK


class SigningKeySource(Protocol):
    def get_signing_key_from_jwt(self, token: str) -> PyJWK: ...
