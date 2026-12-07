from app_bff.application.bff_errors import token_rejected
from app_bff.application.ports.clock import Clock
from app_bff.application.ports.mobile_family_repository import MobileFamilyRepository
from app_bff.application.ports.revocation_repository import RevocationRepository
from app_bff.application.web_settings import WebSettings
from app_bff.domain.mobile_claims import COGNITO_SELF_SERVICE_SCOPE, MOBILE_API_SCOPE, MobileClaims
from app_bff.domain.revocation import revoked
from app_bff.domain.session_policy import REFRESH_TOKEN_MAX_LIFETIME_SECONDS


class MobileAuthenticator:
    def __init__(
        self, revocations: RevocationRepository, families: MobileFamilyRepository, settings: WebSettings, clock: Clock
    ) -> None:
        self._revocations = revocations
        self._families = families
        self._settings = settings
        self._clock = clock

    def authenticate(self, claims: MobileClaims | None) -> MobileClaims:
        if (
            claims is None
            or claims.token_use != "access"
            or claims.client_id != self._settings.mobile_client_id
            or claims.expires_at <= self._clock.now()
            or MOBILE_API_SCOPE not in claims.scopes
            or COGNITO_SELF_SERVICE_SCOPE in claims.scopes
            or not claims.subject
            or not claims.family
            or not 0 < claims.authenticated_at <= claims.issued_at
            or claims.authenticated_at + REFRESH_TOKEN_MAX_LIFETIME_SECONDS <= self._clock.now()
        ):
            raise token_rejected()
        self.check_family(claims.subject, claims.family, claims.authenticated_at)
        return claims

    def check_family(self, account_id: str, family: str, authenticated_at: int) -> None:
        if revoked(authenticated_at, self._revocations.revoked_before(account_id)) or self._families.family_revoked(
            family, self._clock.now()
        ):
            raise token_rejected()
