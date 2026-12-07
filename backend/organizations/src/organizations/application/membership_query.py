from dataclasses import dataclass


@dataclass(frozen=True)
class MembershipQuery:
    tenant_id: str
    person_id: str
    account_id: str
    site_id: str | None
