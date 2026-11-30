import uuid

from app_bff.domain.bff_error import BffError
from app_bff.domain.command_request import CommandRequest
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.idempotency import Idempotency
from app_bff.domain.idempotency_fingerprint import idempotency_fingerprint
from app_bff.domain.problem_code import ProblemCode


def _valid_key(header: str) -> str:
    try:
        return str(uuid.UUID(header))
    except ValueError as error:
        raise BffError(ProblemCode.IDEMPOTENCY_KEY_INVALID, ErrorKind.VALIDATION) from error


def require_idempotency(header: str | None, request: CommandRequest) -> Idempotency:
    if not header:
        raise BffError(ProblemCode.IDEMPOTENCY_KEY_REQUIRED, ErrorKind.VALIDATION)
    return Idempotency(key=_valid_key(header), fingerprint=idempotency_fingerprint(request))
