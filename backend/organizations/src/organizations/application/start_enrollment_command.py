from dataclasses import dataclass

from organizations.application.process_trace import ProcessTrace
from organizations.domain.applicant_name import ApplicantName


@dataclass(frozen=True)
class StartEnrollmentCommand:
    tenant_id: str
    account_id: str
    primary_site_id: str
    applicant: ApplicantName
    idempotency_key: str
    fingerprint: str
    trace: ProcessTrace
