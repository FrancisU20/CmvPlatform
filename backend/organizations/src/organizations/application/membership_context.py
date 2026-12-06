from dataclasses import dataclass

from organizations.domain.grant import Grant
from organizations.domain.membership_status import MembershipStatus


@dataclass(frozen=True)
class MembershipContext:
    tenant_id: str
    person_id: str
    status: MembershipStatus
    active_site_id: str | None
    primary_site_id: str | None
    grants: tuple[Grant, ...]
