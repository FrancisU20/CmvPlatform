from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.problem_code import ProblemCode
from app_bff.domain.session_policy import REFRESH_RETRY_AFTER_SECONDS


def session_required() -> BffError:
    return BffError(ProblemCode.SESSION_REQUIRED, ErrorKind.UNAUTHENTICATED)


def login_rejected() -> BffError:
    return BffError(ProblemCode.LOGIN_REJECTED, ErrorKind.UNAUTHENTICATED)


def token_rejected() -> BffError:
    return BffError(ProblemCode.TOKEN_REJECTED, ErrorKind.UNAUTHENTICATED)


def identity_unavailable() -> BffError:
    return BffError(ProblemCode.IDENTITY_PROVIDER_UNAVAILABLE, ErrorKind.UNAVAILABLE, REFRESH_RETRY_AFTER_SECONDS)


def refresh_in_progress() -> BffError:
    return BffError(ProblemCode.SESSION_REFRESH_IN_PROGRESS, ErrorKind.UNAVAILABLE, REFRESH_RETRY_AFTER_SECONDS)


def privileged_operations_disabled() -> BffError:
    return BffError(ProblemCode.PRIVILEGED_OPERATIONS_DISABLED, ErrorKind.FORBIDDEN)
