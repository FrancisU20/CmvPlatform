from collections.abc import Callable
from typing import Final

from app_bff.application.ports.attempt_limiter import AttemptLimiter
from app_bff.application.ports.clock import Clock
from app_bff.domain.attempt_policy import (
    IDENTITY_DELIVERY_ATTEMPTS,
    IDENTITY_ORIGIN_ATTEMPTS,
    IDENTITY_VERIFICATION_ATTEMPTS,
)
from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.identity_operation import IdentityOperation
from app_bff.domain.problem_code import ProblemCode

ADDRESS_BUCKET: Final = "identity-origin"
VERIFICATION_BUCKET: Final = "identity-verification"
DELIVERY_BUCKET: Final = "identity-delivery"


class IdentityAttemptGuard:
    def __init__(self, limiter: AttemptLimiter, clock: Clock, private_digest: Callable[[str], str]) -> None:
        self._limiter = limiter
        self._clock = clock
        self._private_digest = private_digest

    def check(self, operation: IdentityOperation, email: str, address: str) -> None:
        self.check_origin(address)
        now = self._clock.now()
        bucket, policy = (
            (DELIVERY_BUCKET, IDENTITY_DELIVERY_ATTEMPTS)
            if operation.requests_delivery
            else (VERIFICATION_BUCKET, IDENTITY_VERIFICATION_ATTEMPTS)
        )
        email_wait = self._limiter.retry_after(self._private_digest(f"email:{email}"), bucket, now, policy)
        if email_wait is not None:
            raise BffError(ProblemCode.TOO_MANY_ATTEMPTS, ErrorKind.RATE_LIMITED, email_wait)

    def check_origin(self, address: str) -> None:
        retry_after = self._limiter.retry_after(
            self._private_digest(f"address:{address}"), ADDRESS_BUCKET, self._clock.now(), IDENTITY_ORIGIN_ATTEMPTS
        )
        if retry_after is not None:
            raise BffError(ProblemCode.TOO_MANY_ATTEMPTS, ErrorKind.RATE_LIMITED, retry_after)
