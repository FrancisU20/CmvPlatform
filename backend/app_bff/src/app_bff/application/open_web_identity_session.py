from app_bff.application.bff_errors import identity_unavailable, login_rejected
from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.application.ports.id_token_verifier import IdTokenVerifier
from app_bff.application.ports.revocation_repository import RevocationRepository
from app_bff.application.session_grant import SessionGrant
from app_bff.application.web_session_issuer import WebSessionIssuer
from app_bff.domain.revocation import revoked
from app_bff.domain.token_set import TokenSet


class OpenWebIdentitySession:
    def __init__(self, verifier: IdTokenVerifier, issuer: WebSessionIssuer, revocations: RevocationRepository) -> None:
        self._verifier = verifier
        self._issuer = issuer
        self._revocations = revocations

    def execute(self, tokens: TokenSet) -> SessionGrant:
        try:
            claims = self._verifier.claims(tokens.id_token)
        except IdentityRejectedError:
            raise login_rejected() from None
        except IdentityUnavailableError:
            raise identity_unavailable() from None
        if revoked(claims.authenticated_at, self._revocations.revoked_before(claims.account_id)):
            raise login_rejected()
        return self._issuer.open(claims.account_id, tokens, claims.authenticated_at)
