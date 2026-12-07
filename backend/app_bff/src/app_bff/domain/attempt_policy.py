from typing import Final

from app_bff.domain.attempt_limit import AttemptLimit

ENROLLMENT_BUCKET: Final = "enrollment"
ATTEMPTS_PER_WINDOW: Final = 20
ATTEMPT_WINDOW_SECONDS: Final = 60
ENROLLMENT_ATTEMPTS: Final = AttemptLimit(maximum=ATTEMPTS_PER_WINDOW, window_seconds=ATTEMPT_WINDOW_SECONDS)
IDENTITY_ORIGIN_ATTEMPTS: Final = AttemptLimit(maximum=60, window_seconds=15 * 60)
IDENTITY_VERIFICATION_ATTEMPTS: Final = AttemptLimit(maximum=10, window_seconds=15 * 60)
IDENTITY_DELIVERY_ATTEMPTS: Final = AttemptLimit(maximum=5, window_seconds=60 * 60)
