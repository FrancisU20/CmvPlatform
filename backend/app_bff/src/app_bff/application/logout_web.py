from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.application.ports.identity_provider import IdentityProvider
from app_bff.application.ports.session_repository import SessionRepository
from app_bff.application.web_mutation import WebMutation
from app_bff.application.web_mutation_guard import WebMutationGuard
from app_bff.application.web_session_authenticator import WebSessionAuthenticator


class LogoutWeb:
    def __init__(
        self,
        authenticator: WebSessionAuthenticator,
        guard: WebMutationGuard,
        sessions: SessionRepository,
        identity: IdentityProvider,
    ) -> None:
        self._authenticator = authenticator
        self._guard = guard
        self._sessions = sessions
        self._identity = identity

    def execute(self, mutation: WebMutation) -> bool:
        session = self._authenticator.authenticate(mutation.cookie_secret)
        self._guard.check(session.session_hash, mutation.origin, mutation.csrf_token)
        tokens = self._authenticator.tokens(session)
        self._sessions.delete(session.session_hash)
        try:
            self._identity.revoke(tokens.refresh_token)
        except IdentityRejectedError, IdentityUnavailableError:
            return False
        return True

    def logout_location(self) -> str:
        return self._identity.logout_url()
