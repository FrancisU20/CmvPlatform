from app_bff.application.bff_errors import identity_unavailable
from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.application.ports.clock import Clock
from app_bff.application.ports.identity_provider import IdentityProvider
from app_bff.application.ports.revocation_repository import RevocationRepository
from app_bff.domain.session_policy import REFRESH_TOKEN_MAX_LIFETIME_SECONDS


class RevokeAccountSessions:
    def __init__(self, revocations: RevocationRepository, identity: IdentityProvider, clock: Clock) -> None:
        self._revocations = revocations
        self._identity = identity
        self._clock = clock

    def execute(self, account_id: str) -> None:
        revoked_before = self._clock.now() + 1
        self._revocations.raise_revoked_before(
            account_id, revoked_before, revoked_before + REFRESH_TOKEN_MAX_LIFETIME_SECONDS
        )
        try:
            self._identity.sign_out_everywhere(account_id)
        except (IdentityRejectedError, IdentityUnavailableError) as error:
            raise identity_unavailable() from error
