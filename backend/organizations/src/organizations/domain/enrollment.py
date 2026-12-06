from dataclasses import dataclass
from types import MappingProxyType
from typing import Final

from organizations.domain.applicant_name import ApplicantName
from organizations.domain.enrollment_status import EnrollmentStatus
from organizations.domain.public_enrollment_status import PublicEnrollmentStatus
from organizations.domain.rejection_reason import RejectionReason

PUBLIC_STATUS: Final = MappingProxyType(
    {
        EnrollmentStatus.COMPLETED: PublicEnrollmentStatus.COMPLETED,
        EnrollmentStatus.REJECTED: PublicEnrollmentStatus.REJECTED,
    }
)


@dataclass(frozen=True)
class Enrollment:
    tenant_id: str
    account_id: str
    process_reference: str
    primary_site_id: str
    status: EnrollmentStatus
    applicant: ApplicantName | None
    person_id: str | None
    rejection: RejectionReason | None

    @property
    def public_status(self) -> PublicEnrollmentStatus:
        return PUBLIC_STATUS.get(self.status, PublicEnrollmentStatus.IN_PROGRESS)

    @property
    def open(self) -> bool:
        return self.status is not EnrollmentStatus.REJECTED
