from app_bff.application.bff_errors import token_rejected
from app_bff.application.ports.clock import Clock
from app_bff.application.ports.revocation_repository import RevocationRepository
from app_bff.application.web_settings import WebSettings
from app_bff.domain.mobile_claims import MobileClaims
from app_bff.domain.revocation import revoked

ACCESS_TOKEN_USE = "access"


class MobileAuthenticator:
    def __init__(self, revocations: RevocationRepository, settings: WebSettings, clock: Clock) -> None:
        self._revocations = revocations
        self._settings = settings
        self._clock = clock

    def authenticate(self, claims: MobileClaims | None) -> MobileClaims:
        if claims is None or claims.token_use != ACCESS_TOKEN_USE:
            raise token_rejected()
        if claims.client_id != self._settings.mobile_client_id or claims.expires_at <= self._clock.now():
            raise token_rejected()
        if revoked(claims.issued_at, self._revocations.revoked_before(claims.subject)):
            raise token_rejected()
        return claims
