from typing import Protocol

from organizations.domain.site import Site
from organizations.domain.tenant import Tenant


class TenantDirectory(Protocol):
    def find_tenant(self, tenant_id: str) -> Tenant | None: ...

    def sites(self, tenant_id: str) -> tuple[Site, ...]: ...

    def find_site(self, tenant_id: str, site_id: str) -> Site | None: ...

    def save(self, tenant: Tenant, sites: tuple[Site, ...]) -> None: ...
