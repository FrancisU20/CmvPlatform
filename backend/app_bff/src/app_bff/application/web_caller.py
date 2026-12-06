from app_bff.application.web_mutation import WebMutation
from app_bff.application.web_mutation_guard import WebMutationGuard
from app_bff.application.web_session_authenticator import WebSessionAuthenticator


class WebCaller:
    def __init__(self, authenticator: WebSessionAuthenticator, guard: WebMutationGuard) -> None:
        self._authenticator = authenticator
        self._guard = guard

    def reader(self, cookie_secret: str | None) -> str:
        return self._authenticator.authenticate(cookie_secret).account_id

    def writer(self, mutation: WebMutation) -> str:
        session = self._authenticator.authenticate(mutation.cookie_secret)
        self._guard.check(session.session_hash, mutation.origin, mutation.csrf_token)
        return session.account_id
