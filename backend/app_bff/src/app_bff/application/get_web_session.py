from app_bff.application.ports.csrf_signer import CsrfSigner
from app_bff.application.web_session_authenticator import WebSessionAuthenticator
from app_bff.application.web_session_view import WebSessionView


class GetWebSession:
    def __init__(self, authenticator: WebSessionAuthenticator, signer: CsrfSigner) -> None:
        self._authenticator = authenticator
        self._signer = signer

    def execute(self, cookie_secret: str | None) -> WebSessionView:
        session = self._authenticator.authenticate(cookie_secret)
        return WebSessionView(csrf_token=self._signer.sign(session.session_hash), expires_at=session.expires_at)
