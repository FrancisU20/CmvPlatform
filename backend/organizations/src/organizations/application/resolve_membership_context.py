from organizations.application.membership_context import MembershipContext
from organizations.application.membership_query import MembershipQuery
from organizations.application.ports.membership_directory import MembershipDirectory
from organizations.application.ports.tenant_directory import TenantDirectory
from organizations.domain.membership_status import MembershipStatus
from organizations.domain.organizations_error import OrganizationsError, site_not_found
from organizations.domain.organizations_problem import OrganizationsProblem
from organizations.domain.problem_kind import ProblemKind


def _membership_not_found() -> OrganizationsError:
    return OrganizationsError(OrganizationsProblem.MEMBERSHIP_NOT_FOUND, ProblemKind.NOT_FOUND)


class ResolveMembershipContext:
    def __init__(self, tenants: TenantDirectory, memberships: MembershipDirectory) -> None:
        self._tenants = tenants
        self._memberships = memberships

    def execute(self, query: MembershipQuery) -> MembershipContext:
        tenant = self._tenants.find_tenant(query.tenant_id)
        membership = self._memberships.find(query.tenant_id, query.person_id)
        if (
            tenant is None
            or not tenant.active
            or membership is None
            or membership.account_id != query.account_id
            or membership.status is MembershipStatus.WITHDRAWN
        ):
            raise _membership_not_found()
        if query.site_id is not None:
            site = self._tenants.find_site(query.tenant_id, query.site_id)
            if site is None or not site.active:
                raise site_not_found()
        return MembershipContext(
            tenant_id=query.tenant_id,
            person_id=query.person_id,
            status=membership.status,
            active_site_id=query.site_id or membership.primary_site_id,
            primary_site_id=membership.primary_site_id,
            grants=self._memberships.grants(query.tenant_id, query.person_id),
        )
