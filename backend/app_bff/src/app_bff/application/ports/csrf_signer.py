from typing import Protocol


class CsrfSigner(Protocol):
    def sign(self, session_hash: str) -> str: ...

    def verify(self, session_hash: str, token: str) -> bool: ...
