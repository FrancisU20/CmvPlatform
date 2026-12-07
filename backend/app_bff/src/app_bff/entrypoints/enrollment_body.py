import json
import uuid
from typing import Final

from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.json_value import JsonValue
from app_bff.domain.problem_code import ProblemCode

NAME_FIELDS: Final = ("givenName", "familyName")
SITE_FIELD: Final = "primarySiteId"
MAX_NAME_LENGTH: Final = 80


def _invalid() -> BffError:
    return BffError(ProblemCode.REQUEST_INVALID, ErrorKind.VALIDATION)


def _valid_name(value: JsonValue) -> bool:
    return isinstance(value, str) and 0 < len(value) <= MAX_NAME_LENGTH


def _valid_identifier(value: JsonValue) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return str(uuid.UUID(value)) == value
    except ValueError:
        return False


def identifier_parameter(value: str) -> str:
    if not _valid_identifier(value):
        raise _invalid()
    return value


def read_enrollment(raw_body: str | None) -> dict[str, JsonValue]:
    try:
        body = json.loads(raw_body or "")
    except ValueError as error:
        raise _invalid() from error
    if not isinstance(body, dict) or set(body) != {SITE_FIELD, *NAME_FIELDS}:
        raise _invalid()
    if not _valid_identifier(body[SITE_FIELD]) or not all(_valid_name(body[field]) for field in NAME_FIELDS):
        raise _invalid()
    return body
