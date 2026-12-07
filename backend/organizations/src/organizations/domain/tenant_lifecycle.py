from enum import StrEnum


class TenantLifecycle(StrEnum):
    ACTIVE = "Active"
    SUSPENDED = "Suspended"
    CLOSED = "Closed"
