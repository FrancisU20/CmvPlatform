import json
from http import HTTPStatus
from types import MappingProxyType
from typing import Final

from aws_lambda_powertools.event_handler import Response

from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind

PROBLEM_MEDIA_TYPE: Final = "application/problem+json"
PROBLEM_TYPE_PREFIX: Final = "urn:cmvplatform:problem:"

STATUS_BY_KIND: Final = MappingProxyType(
    {
        ErrorKind.VALIDATION: HTTPStatus.BAD_REQUEST,
        ErrorKind.UNAUTHENTICATED: HTTPStatus.UNAUTHORIZED,
        ErrorKind.FORBIDDEN: HTTPStatus.FORBIDDEN,
        ErrorKind.NOT_FOUND: HTTPStatus.NOT_FOUND,
        ErrorKind.CONFLICT: HTTPStatus.CONFLICT,
        ErrorKind.BUSINESS_RULE: HTTPStatus.UNPROCESSABLE_CONTENT,
        ErrorKind.RATE_LIMITED: HTTPStatus.TOO_MANY_REQUESTS,
        ErrorKind.UNEXPECTED: HTTPStatus.INTERNAL_SERVER_ERROR,
        ErrorKind.UNAVAILABLE: HTTPStatus.SERVICE_UNAVAILABLE,
    }
)

TITLE_BY_KIND: Final = MappingProxyType(
    {
        ErrorKind.VALIDATION: "Solicitud inválida",
        ErrorKind.UNAUTHENTICATED: "Autenticación requerida",
        ErrorKind.FORBIDDEN: "Operación no permitida",
        ErrorKind.NOT_FOUND: "Recurso no encontrado",
        ErrorKind.CONFLICT: "Conflicto",
        ErrorKind.BUSINESS_RULE: "Regla de negocio incumplida",
        ErrorKind.RATE_LIMITED: "Demasiados intentos",
        ErrorKind.UNEXPECTED: "Error inesperado",
        ErrorKind.UNAVAILABLE: "Servicio no disponible",
    }
)


def problem_type(code: str) -> str:
    return f"{PROBLEM_TYPE_PREFIX}{code.lower().replace('_', '-')}"


def problem_response(error: BffError, request_id: str) -> Response[str]:
    status = STATUS_BY_KIND[error.kind]
    body = {
        "type": problem_type(error.code),
        "title": TITLE_BY_KIND[error.kind],
        "status": int(status),
        "code": error.code,
        "requestId": request_id,
    }
    retry = {"Retry-After": str(error.retry_after_seconds)} if error.retry_after_seconds else {}
    return Response(
        status_code=int(status),
        content_type=PROBLEM_MEDIA_TYPE,
        body=json.dumps(body),
        headers={"Cache-Control": "no-store", **retry},
    )
