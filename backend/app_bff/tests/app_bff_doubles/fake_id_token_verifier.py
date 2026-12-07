from dataclasses import dataclass

from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.domain.web_identity_claims import WebIdentityClaims

from app_bff_doubles.mutable_clock import MutableClock


@dataclass
class FakeIdTokenVerifier:
    account: str
    clock: MutableClock
    rejected: bool = False
    authenticated_at: int | None = None

    def claims(self, id_token: str) -> WebIdentityClaims:
        if self.rejected or not id_token:
            raise IdentityRejectedError
        return WebIdentityClaims(self.account, self.authenticated_at or self.clock.now())
