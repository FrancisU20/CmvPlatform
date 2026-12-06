from enum import StrEnum


class ProblemKind(StrEnum):
    VALIDATION = "Validation"
    FORBIDDEN = "Forbidden"
    NOT_FOUND = "NotFound"
    CONFLICT = "Conflict"
    UNAVAILABLE = "Unavailable"
    UNEXPECTED = "Unexpected"
