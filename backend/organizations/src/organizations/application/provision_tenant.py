from organizations.application.ports.tenant_directory import TenantDirectory
from organizations.domain.site import Site
from organizations.domain.tenant import Tenant


class ProvisionTenant:
    def __init__(self, tenants: TenantDirectory) -> None:
        self._tenants = tenants

    def execute(self, tenant: Tenant, sites: tuple[Site, ...]) -> None:
        if any(site.tenant_id != tenant.tenant_id for site in sites):
            raise ValueError("every site must belong to the provisioned tenant")
        self._tenants.save(tenant, sites)
