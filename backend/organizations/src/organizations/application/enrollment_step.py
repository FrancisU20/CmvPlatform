from dataclasses import dataclass


@dataclass(frozen=True)
class EnrollmentStep:
    tenant_id: str
    account_id: str
    process_reference: str
