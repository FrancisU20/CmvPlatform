from enum import StrEnum


class TenantOperation(StrEnum):
    GET_ENROLLMENT_OPTIONS = "GetEnrollmentOptions"
    START_ENROLLMENT = "StartEnrollment"
    GET_MY_ENROLLMENT = "GetMyEnrollment"
    RESOLVE_MEMBERSHIP_CONTEXT = "ResolveMembershipContext"
    RESOLVE_PERSON_FOR_ACCOUNT = "ResolvePersonForAccount"
