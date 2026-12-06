from enum import StrEnum


class MembershipStatus(StrEnum):
    PENDING = "Pending"
    PENDING_GUARDIAN_CONSENT = "PendingGuardianConsent"
    ACTIVE = "Active"
    WITHDRAWN = "Withdrawn"
