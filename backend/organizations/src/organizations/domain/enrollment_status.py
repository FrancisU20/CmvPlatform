from enum import StrEnum


class EnrollmentStatus(StrEnum):
    PENDING = "Pending"
    PERSON_REGISTERED = "PersonRegistered"
    MEMBERSHIP_CREATED = "MembershipCreated"
    COMPLETED = "Completed"
    REJECTED = "Rejected"
