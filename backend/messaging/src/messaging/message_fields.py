import uuid
from collections.abc import Mapping

from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.json_value import JsonValue


def text(message: Mapping[str, JsonValue], field: str) -> str:
    value = message.get(field)
    if not isinstance(value, str) or not value:
        raise InvocationRejectedError(field)
    return value


def optional_text(message: Mapping[str, JsonValue], field: str) -> str | None:
    value = message.get(field)
    if value is None:
        return None
    return text(message, field)


def identifier(message: Mapping[str, JsonValue], field: str) -> str:
    value = text(message, field)
    try:
        return str(uuid.UUID(value))
    except ValueError as error:
        raise InvocationRejectedError(field) from error


def optional_identifier(message: Mapping[str, JsonValue], field: str) -> str | None:
    if message.get(field) is None:
        return None
    return identifier(message, field)


def mapping(message: Mapping[str, JsonValue], field: str) -> Mapping[str, JsonValue]:
    value = message.get(field)
    if not isinstance(value, dict):
        raise InvocationRejectedError(field)
    return value


def sequence(message: Mapping[str, JsonValue], field: str) -> list[JsonValue]:
    value = message.get(field)
    if not isinstance(value, list):
        raise InvocationRejectedError(field)
    return value
