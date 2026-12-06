from enum import StrEnum


class MembershipCreation(StrEnum):
    CREATED = "Created"
    TENANT_NOT_ACCEPTING = "TenantNotAccepting"
    STALE = "Stale"
