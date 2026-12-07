from app_bff.application.bff_errors import identity_unavailable, refresh_in_progress, session_required
from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.application.ports.clock import Clock
from app_bff.application.ports.member_identity import MemberIdentity
from app_bff.application.ports.revocation_repository import RevocationRepository
from app_bff.application.ports.session_repository import SessionRepository
from app_bff.application.ports.value_sealer import ValueSealer
from app_bff.application.sealed_value_rejected import SealedValueRejectedError
from app_bff.domain.revocation import revoked
from app_bff.domain.secret_digest import secret_digest
from app_bff.domain.session_policy import REFRESH_LEASE_SECONDS
from app_bff.domain.token_set import TokenSet
from app_bff.domain.web_session import WebSession


class WebSessionAuthenticator:
    def __init__(
        self,
        sessions: SessionRepository,
        revocations: RevocationRepository,
        identity: MemberIdentity,
        sealer: ValueSealer,
        clock: Clock,
    ) -> None:
        self._sessions = sessions
        self._revocations = revocations
        self._identity = identity
        self._sealer = sealer
        self._clock = clock

    def authenticate(self, cookie_secret: str | None) -> WebSession:
        if not cookie_secret:
            raise session_required()
        session = self._sessions.find(secret_digest(cookie_secret))
        now = self._clock.now()
        if session is None or session.expired(now):
            raise session_required()
        if revoked(session.created_at, self._revocations.revoked_before(session.account_id)):
            self._sessions.delete(session.session_hash)
            raise session_required()
        return self._refreshed(session, now) if session.refresh_due(now) else session

    def tokens(self, session: WebSession) -> TokenSet:
        try:
            payload = self._sealer.unseal(session.sealed_tokens, session.session_hash.encode())
        except SealedValueRejectedError as error:
            self._sessions.delete(session.session_hash)
            raise session_required() from error
        return TokenSet.from_bytes(payload, session.access_expires_at)

    def _refreshed(self, session: WebSession, now: int) -> WebSession:
        lease_until = now + REFRESH_LEASE_SECONDS
        if not self._sessions.acquire_refresh_lease(session, lease_until, now):
            return self._current_or_retry(session, now)
        try:
            renewed = self._identity.refresh(self.tokens(session).refresh_token)
        except IdentityRejectedError as error:
            self._sessions.delete(session.session_hash)
            raise session_required() from error
        except IdentityUnavailableError as error:
            if session.access_valid(now):
                return session
            raise identity_unavailable() from error
        updated = session.refreshed(
            self._sealer.seal(renewed.to_bytes(), session.session_hash.encode()), renewed.access_expires_at
        )
        return updated if self._sessions.save_refreshed(updated, lease_until) else self._current_or_retry(session, now)

    def _current_or_retry(self, session: WebSession, now: int) -> WebSession:
        if session.access_valid(now):
            return session
        raise refresh_in_progress()
