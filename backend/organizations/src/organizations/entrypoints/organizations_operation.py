from enum import StrEnum


class OrganizationsOperation(StrEnum):
    GET_ENROLLMENT_OPTIONS = "GetEnrollmentOptions"
    START_ENROLLMENT = "StartEnrollment"
    GET_MY_ENROLLMENT = "GetMyEnrollment"
    RESOLVE_MEMBERSHIP_CONTEXT = "ResolveMembershipContext"
