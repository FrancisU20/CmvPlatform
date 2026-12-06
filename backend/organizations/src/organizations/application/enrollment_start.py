from dataclasses import dataclass

from organizations.application.idempotency_scope import IdempotencyScope
from organizations.application.process_trace import ProcessTrace
from organizations.application.stored_reply import StoredReply
from organizations.domain.enrollment import Enrollment


@dataclass(frozen=True)
class EnrollmentStart:
    enrollment: Enrollment
    scope: IdempotencyScope
    stored: StoredReply
    trace: ProcessTrace
    now: int
