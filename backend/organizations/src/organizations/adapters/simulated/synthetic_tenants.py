from typing import Final

from organizations.domain.enrollment_policy import EnrollmentPolicy
from organizations.domain.site import Site
from organizations.domain.site_status import SiteStatus
from organizations.domain.tenant import Tenant
from organizations.domain.tenant_lifecycle import TenantLifecycle

NORTH_TENANT_ID: Final = "6f1b8d0e-0000-4000-8000-0000000a0001"
SOUTH_TENANT_ID: Final = "6f1b8d0e-0000-4000-8000-0000000b0001"

SYNTHETIC_TENANTS: Final = (
    (
        Tenant(NORTH_TENANT_ID, "Iglesia Sintética Norte", TenantLifecycle.ACTIVE, EnrollmentPolicy.OPEN),
        (
            Site("6f1b8d0e-0000-4000-8000-0000000a0011", NORTH_TENANT_ID, "Sede Quito", SiteStatus.ACTIVE),
            Site("6f1b8d0e-0000-4000-8000-0000000a0012", NORTH_TENANT_ID, "Sede Ibarra", SiteStatus.ACTIVE),
        ),
    ),
    (
        Tenant(SOUTH_TENANT_ID, "Iglesia Sintética Sur", TenantLifecycle.ACTIVE, EnrollmentPolicy.OPEN),
        (Site("6f1b8d0e-0000-4000-8000-0000000b0011", SOUTH_TENANT_ID, "Sede Cuenca", SiteStatus.ACTIVE),),
    ),
)
