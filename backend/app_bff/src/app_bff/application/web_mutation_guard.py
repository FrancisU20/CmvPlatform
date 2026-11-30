from app_bff.application.ports.csrf_signer import CsrfSigner
from app_bff.application.web_settings import WebSettings
from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.problem_code import ProblemCode


class WebMutationGuard:
    def __init__(self, signer: CsrfSigner, settings: WebSettings) -> None:
        self._signer = signer
        self._settings = settings

    def check(self, session_hash: str, origin: str | None, csrf_token: str | None) -> None:
        if origin != self._settings.app_origin:
            raise BffError(ProblemCode.ORIGIN_REJECTED, ErrorKind.FORBIDDEN)
        if not csrf_token or not self._signer.verify(session_hash, csrf_token):
            raise BffError(ProblemCode.CSRF_REJECTED, ErrorKind.FORBIDDEN)
