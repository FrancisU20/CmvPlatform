from dataclasses import dataclass

from organizations.domain.enrollment_policy import EnrollmentPolicy
from organizations.domain.tenant_lifecycle import TenantLifecycle


@dataclass(frozen=True)
class Tenant:
    tenant_id: str
    display_name: str
    lifecycle: TenantLifecycle
    enrollment_policy: EnrollmentPolicy

    @property
    def active(self) -> bool:
        return self.lifecycle is TenantLifecycle.ACTIVE

    @property
    def accepts_enrollment(self) -> bool:
        return self.active and self.enrollment_policy is EnrollmentPolicy.OPEN
