import json
import re
from typing import Final

from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.identity_input import IdentityInput
from app_bff.domain.identity_operation import IdentityOperation
from app_bff.domain.json_value import JsonValue
from app_bff.domain.problem_code import ProblemCode

EMAIL_PATTERN: Final = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
EMAIL_MAX_LENGTH: Final = 254
PASSWORD_MAX_LENGTH: Final = 256
MINIMUM_CREDENTIAL_LENGTH: Final = 12
UPPERCASE_PATTERN: Final = re.compile(r"[A-Z]")
DIGIT_PATTERN: Final = re.compile(r"[0-9]")
SPACE: Final = " "
CODE_LENGTH: Final = 6
IDENTITY_MAX_BODY_LENGTH: Final = 4096
EMAIL_FIELD: Final = "email"
AGE_FIELD: Final = "ageConfirmed"
CREDENTIAL_FIELD: Final = "password"
CODE_FIELD: Final = "code"
REFRESH_FIELD: Final = "refreshToken"
_FIELDS: Final = {
    IdentityOperation.REGISTER: {EMAIL_FIELD, CREDENTIAL_FIELD, AGE_FIELD},
    IdentityOperation.CONFIRM: {EMAIL_FIELD, CODE_FIELD},
    IdentityOperation.RESEND: {EMAIL_FIELD},
    IdentityOperation.LOGIN: {EMAIL_FIELD, CREDENTIAL_FIELD},
    IdentityOperation.REQUEST_RECOVERY: {EMAIL_FIELD},
    IdentityOperation.COMPLETE_RECOVERY: {EMAIL_FIELD, CODE_FIELD, CREDENTIAL_FIELD},
}


def _invalid() -> BffError:
    return BffError(ProblemCode.REQUEST_INVALID, ErrorKind.VALIDATION)


def _body(raw: str | None, content_type: str | None, fields: set[str]) -> dict[str, JsonValue]:
    if content_type is None or content_type.partition(";")[0].strip().lower() != "application/json":
        raise _invalid()
    if not raw or len(raw) > IDENTITY_MAX_BODY_LENGTH:
        raise _invalid()
    try:
        body: JsonValue = json.loads(raw)
    except ValueError, RecursionError:
        raise _invalid() from None
    if not isinstance(body, dict) or set(body) != fields:
        raise _invalid()
    return body


def _field(body: dict[str, JsonValue], field: str, maximum: int) -> str:
    value = body.get(field)
    if not isinstance(value, str) or not value or len(value) > maximum:
        raise _invalid()
    return value


def read_identity(operation: IdentityOperation, raw: str | None, content_type: str | None) -> IdentityInput:
    body = _body(raw, content_type, _FIELDS[operation])
    if operation == IdentityOperation.REGISTER and body.get(AGE_FIELD) is not True:
        raise _invalid()
    email = _field(body, EMAIL_FIELD, EMAIL_MAX_LENGTH).strip().lower()
    if not email.isascii() or not EMAIL_PATTERN.fullmatch(email):
        raise _invalid()
    password = _field(body, CREDENTIAL_FIELD, PASSWORD_MAX_LENGTH) if CREDENTIAL_FIELD in body else ""
    if operation in {IdentityOperation.REGISTER, IdentityOperation.COMPLETE_RECOVERY} and not (
        len(password) >= MINIMUM_CREDENTIAL_LENGTH
        and UPPERCASE_PATTERN.search(password)
        and DIGIT_PATTERN.search(password)
        and not (password.startswith(SPACE) or password.endswith(SPACE))
    ):
        raise _invalid()
    code = _field(body, CODE_FIELD, CODE_LENGTH) if CODE_FIELD in body else ""
    if code and (len(code) != CODE_LENGTH or not code.isascii() or not code.isdecimal()):
        raise _invalid()
    return IdentityInput(email, password, code)


def read_refresh(raw: str | None, content_type: str | None) -> str:
    return _field(_body(raw, content_type, {REFRESH_FIELD}), REFRESH_FIELD, IDENTITY_MAX_BODY_LENGTH)
