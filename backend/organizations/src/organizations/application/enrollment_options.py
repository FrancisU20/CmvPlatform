from dataclasses import dataclass

from organizations.domain.site import Site
from organizations.domain.tenant import Tenant


@dataclass(frozen=True)
class EnrollmentOptions:
    tenant: Tenant
    sites: tuple[Site, ...]
