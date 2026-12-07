import hmac
from ipaddress import IPv4Address, ip_address
from typing import Final

from app_bff.application.identity_challenge import IdentityChallenge
from app_bff.application.ports.clock import Clock
from app_bff.application.ports.csrf_signer import CsrfSigner
from app_bff.application.ports.secret_source import SecretSource
from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.problem_code import ProblemCode
from app_bff.domain.secret_digest import secret_digest

IDENTITY_CHALLENGE_SECONDS: Final = 10 * 60
BINDER_SEPARATOR: Final = "."


def _origin_rejected() -> BffError:
    return BffError(ProblemCode.ORIGIN_REJECTED, ErrorKind.FORBIDDEN)


def client_address(value: str) -> str:
    try:
        address = ip_address(value)
    except ValueError:
        raise _origin_rejected() from None
    if isinstance(address, IPv4Address):
        return str(address)
    return str(address.ipv4_mapped or address)


class WebIdentityGuard:
    def __init__(self, signer: CsrfSigner, clock: Clock, secrets: SecretSource, app_origin: str) -> None:
        self._signer = signer
        self._clock = clock
        self._secrets = secrets
        self._app_origin = app_origin

    def start(self) -> IdentityChallenge:
        binder = f"{self._clock.now()}{BINDER_SEPARATOR}{self._secrets.new_secret()}"
        return IdentityChallenge(binder, self._signer.sign(self._context(binder)))

    def check(self, origin: str | None, binder: str | None, csrf_token: str | None) -> None:
        if origin != self._app_origin:
            raise _origin_rejected()
        if not binder or not csrf_token or not self._active(binder):
            raise BffError(ProblemCode.CSRF_REJECTED, ErrorKind.FORBIDDEN)
        if not self._signer.verify(self._context(binder), csrf_token):
            raise BffError(ProblemCode.CSRF_REJECTED, ErrorKind.FORBIDDEN)

    def _active(self, binder: str) -> bool:
        issued, separator, secret = binder.partition(BINDER_SEPARATOR)
        if not separator or not secret or not issued.isascii() or not issued.isdecimal() or len(issued) > 12:
            return False
        return 0 <= self._clock.now() - int(issued) < IDENTITY_CHALLENGE_SECONDS

    @staticmethod
    def _context(binder: str) -> str:
        return secret_digest(f"web-identity:{binder}")


def cloudfront_address(secret: str, presented: str, address: str) -> str:
    if not secret or not hmac.compare_digest(secret.encode(), presented.encode()):
        raise _origin_rejected()
    host, separator, port = address.rpartition(":")
    if not separator or not host or not port.isascii() or not port.isdecimal():
        raise _origin_rejected()
    return client_address(host.removeprefix("[").removesuffix("]"))
