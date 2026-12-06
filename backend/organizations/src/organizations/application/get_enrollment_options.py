from organizations.application.enrollment_options import EnrollmentOptions
from organizations.application.ports.tenant_directory import TenantDirectory
from organizations.domain.organizations_error import tenant_not_found


class GetEnrollmentOptions:
    def __init__(self, tenants: TenantDirectory) -> None:
        self._tenants = tenants

    def execute(self, tenant_id: str) -> EnrollmentOptions:
        tenant = self._tenants.find_tenant(tenant_id)
        if tenant is None or not tenant.accepts_enrollment:
            raise tenant_not_found()
        sites = tuple(site for site in self._tenants.sites(tenant_id) if site.active)
        if not sites:
            raise tenant_not_found()
        return EnrollmentOptions(tenant, sites)
