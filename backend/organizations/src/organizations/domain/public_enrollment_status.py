from enum import StrEnum


class PublicEnrollmentStatus(StrEnum):
    IN_PROGRESS = "InProgress"
    COMPLETED = "Completed"
    REJECTED = "Rejected"
