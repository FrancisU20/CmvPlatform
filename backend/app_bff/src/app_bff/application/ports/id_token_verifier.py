from typing import Protocol


class IdTokenVerifier(Protocol):
    def account_id(self, id_token: str, expected_nonce: str) -> str: ...
