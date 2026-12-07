from typing import Protocol

from app_bff.domain.web_identity_claims import WebIdentityClaims


class IdTokenVerifier(Protocol):
    def claims(self, id_token: str) -> WebIdentityClaims: ...
