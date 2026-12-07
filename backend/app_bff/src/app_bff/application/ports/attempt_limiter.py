from typing import Protocol

from app_bff.domain.attempt_limit import AttemptLimit
from app_bff.domain.attempt_policy import ENROLLMENT_ATTEMPTS


class AttemptLimiter(Protocol):
    def retry_after(
        self, account_id: str, bucket: str, now: int, limit: AttemptLimit = ENROLLMENT_ATTEMPTS
    ) -> int | None: ...
