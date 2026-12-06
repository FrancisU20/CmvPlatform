from dataclasses import dataclass

from organizations.domain.membership_status import MembershipStatus


@dataclass(frozen=True)
class Membership:
    tenant_id: str
    person_id: str
    account_id: str
    status: MembershipStatus
    primary_site_id: str | None
