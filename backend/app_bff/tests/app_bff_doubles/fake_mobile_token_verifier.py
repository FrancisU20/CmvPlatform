from dataclasses import dataclass

from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.domain.mobile_claims import MOBILE_API_SCOPE, MobileClaims

from app_bff_doubles.mutable_clock import MutableClock


@dataclass
class FakeMobileTokenVerifier:
    account_id: str
    client_id: str
    clock: MutableClock

    def claims(self, access_token: str) -> MobileClaims:
        if not access_token.startswith("synthetic-"):
            raise IdentityRejectedError
        now = self.clock.now()
        family = access_token.removeprefix("synthetic-").partition("-")[0]
        return MobileClaims(
            self.account_id, self.client_id, "access", now, now + 600, now, family, frozenset({MOBILE_API_SCOPE})
        )
