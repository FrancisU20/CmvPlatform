from dataclasses import dataclass

from organizations.domain.enrollment import Enrollment
from organizations.domain.public_enrollment_status import PublicEnrollmentStatus
from organizations.domain.rejection_reason import RejectionReason


@dataclass(frozen=True)
class EnrollmentView:
    tenant_id: str
    status: PublicEnrollmentStatus
    reason: RejectionReason | None

    @classmethod
    def of(cls, enrollment: Enrollment) -> EnrollmentView:
        return cls(enrollment.tenant_id, enrollment.public_status, enrollment.rejection)
