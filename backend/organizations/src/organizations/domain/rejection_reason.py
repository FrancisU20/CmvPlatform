from enum import StrEnum


class RejectionReason(StrEnum):
    TENANT_NOT_ACCEPTING = "TENANT_NOT_ACCEPTING"
    PERSON_REJECTED = "PERSON_REJECTED"
