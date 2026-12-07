from typing import Protocol

from app_bff.domain.mobile_claims import MobileClaims


class MobileTokenVerifier(Protocol):
    def claims(self, access_token: str) -> MobileClaims: ...
