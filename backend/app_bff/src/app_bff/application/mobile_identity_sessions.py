import base64
from dataclasses import replace
from typing import Final

from app_bff.application.bff_errors import identity_unavailable, token_rejected
from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.application.mobile_session_dependencies import MobileSessionDependencies
from app_bff.application.sealed_value_rejected import SealedValueRejectedError
from app_bff.domain.mobile_claims import MobileClaims
from app_bff.domain.mobile_refresh_grant import MobileRefreshGrant
from app_bff.domain.mobile_session_view import MobileSessionView
from app_bff.domain.sealed_value import SealedValue
from app_bff.domain.session_policy import REFRESH_TOKEN_MAX_LIFETIME_SECONDS
from app_bff.domain.token_set import TokenSet

REFRESH_CONTEXT: Final = b"cmv-mobile-refresh-v1"


class MobileIdentitySessions:
    def __init__(self, dependencies: MobileSessionDependencies) -> None:
        self._deps = dependencies

    def issue(self, tokens: TokenSet) -> MobileSessionView:
        claims = self._verified(tokens)
        grant = MobileRefreshGrant(
            claims.subject,
            claims.family,
            claims.authenticated_at,
            claims.authenticated_at + REFRESH_TOKEN_MAX_LIFETIME_SECONDS,
            tokens.refresh_token,
        )
        return self._view(tokens, claims, grant)

    def refresh(self, credential: str) -> MobileSessionView:
        grant = self._unseal(credential)
        self._deps.authenticator.check_family(grant.account_id, grant.family, grant.authenticated_at)
        try:
            tokens = self._deps.identity.refresh(grant.refresh_token)
        except IdentityRejectedError:
            raise token_rejected() from None
        except IdentityUnavailableError:
            raise identity_unavailable() from None
        claims = self._verified(tokens)
        if (claims.subject, claims.family, claims.authenticated_at) != (
            grant.account_id,
            grant.family,
            grant.authenticated_at,
        ):
            raise token_rejected()
        return self._view(tokens, claims, replace(grant, refresh_token=tokens.refresh_token))

    def logout(self, credential: str) -> None:
        grant = self._unseal(credential)
        self._deps.revocations.revoke_family(grant.family, grant.expires_at)
        try:
            self._deps.identity.revoke(grant.refresh_token)
        except IdentityRejectedError:
            return
        except IdentityUnavailableError:
            raise identity_unavailable() from None

    def _verified(self, tokens: TokenSet) -> MobileClaims:
        try:
            return self._deps.authenticator.authenticate(self._deps.verifier.claims(tokens.access_token))
        except IdentityRejectedError:
            raise token_rejected() from None
        except IdentityUnavailableError:
            raise identity_unavailable() from None

    def _view(self, tokens: TokenSet, claims: MobileClaims, grant: MobileRefreshGrant) -> MobileSessionView:
        sealed = self._deps.sealer.seal(grant.to_bytes(), REFRESH_CONTEXT)
        nonce = base64.urlsafe_b64encode(sealed.nonce).decode("ascii")
        ciphertext = base64.urlsafe_b64encode(sealed.ciphertext).decode("ascii")
        return MobileSessionView(
            tokens.access_token, f"{sealed.key_id}.{nonce}.{ciphertext}", min(claims.expires_at, grant.expires_at)
        )

    def _unseal(self, credential: str) -> MobileRefreshGrant:
        try:
            key_id, nonce, ciphertext = credential.split(".")
            sealed = SealedValue(key_id, base64.urlsafe_b64decode(nonce), base64.urlsafe_b64decode(ciphertext))
            grant = MobileRefreshGrant.from_bytes(self._deps.sealer.unseal(sealed, REFRESH_CONTEXT))
        except ValueError, SealedValueRejectedError:
            raise token_rejected() from None
        if grant.expires_at <= self._deps.clock.now():
            raise token_rejected()
        return grant
