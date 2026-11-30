import hashlib
import json

from app_bff.domain.bff_error import BffError
from app_bff.domain.command_request import CommandRequest
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.json_value import JsonValue
from app_bff.domain.problem_code import ProblemCode


def _has_non_integer(value: JsonValue) -> bool:
    if isinstance(value, float):
        return True
    if isinstance(value, list):
        return any(_has_non_integer(element) for element in value)
    if isinstance(value, dict):
        return any(_has_non_integer(element) for element in value.values())
    return False


def _canonical(value: JsonValue) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def idempotency_fingerprint(request: CommandRequest) -> str:
    if _has_non_integer(request.body):
        raise BffError(ProblemCode.REQUEST_INVALID, ErrorKind.VALIDATION)
    path_parameters: dict[str, JsonValue] = dict(sorted(request.path_parameters.items()))
    material: JsonValue = {
        "method": request.method.upper(),
        "route": request.route_template,
        "pathParameters": path_parameters,
        "body": request.body,
    }
    return hashlib.sha256(_canonical(material).encode("utf-8")).hexdigest()
