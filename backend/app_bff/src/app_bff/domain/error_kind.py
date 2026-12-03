from enum import StrEnum


class ErrorKind(StrEnum):
    VALIDATION = "Validation"
    UNAUTHENTICATED = "Unauthenticated"
    FORBIDDEN = "Forbidden"
    NOT_FOUND = "NotFound"
    CONFLICT = "Conflict"
    BUSINESS_RULE = "BusinessRule"
    RATE_LIMITED = "RateLimited"
    UNEXPECTED = "Unexpected"
    UNAVAILABLE = "Unavailable"
