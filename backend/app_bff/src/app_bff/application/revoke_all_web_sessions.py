from app_bff.application.ports.session_repository import SessionRepository
from app_bff.application.revoke_account_sessions import RevokeAccountSessions
from app_bff.application.web_mutation import WebMutation
from app_bff.application.web_mutation_guard import WebMutationGuard
from app_bff.application.web_session_authenticator import WebSessionAuthenticator


class RevokeAllWebSessions:
    def __init__(
        self,
        authenticator: WebSessionAuthenticator,
        guard: WebMutationGuard,
        sessions: SessionRepository,
        revoke: RevokeAccountSessions,
    ) -> None:
        self._authenticator = authenticator
        self._guard = guard
        self._sessions = sessions
        self._revoke = revoke

    def execute(self, mutation: WebMutation) -> None:
        session = self._authenticator.authenticate(mutation.cookie_secret)
        self._guard.check(session.session_hash, mutation.origin, mutation.csrf_token)
        self._sessions.delete(session.session_hash)
        self._revoke.execute(session.account_id)
