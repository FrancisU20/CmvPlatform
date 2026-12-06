import json
import time
from collections.abc import Callable
from http import HTTPStatus
from typing import Final

from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response
from aws_lambda_powertools.event_handler.middlewares import NextMiddleware
from observability.log_event import LogEvent
from observability.outcome import Outcome
from observability.structured_logger import StructuredLogger

from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.problem_code import ProblemCode
from app_bff.entrypoints.problem_response import PROBLEM_MEDIA_TYPE, problem_response

type Middleware = Callable[[APIGatewayHttpResolver, NextMiddleware], Response[str]]

REDIRECTED_ERROR_CONTEXT: Final = "redirected_error"
UNMATCHED_ROUTE: Final = "UNMATCHED"
FAILED_KINDS: Final = frozenset({ErrorKind.UNEXPECTED, ErrorKind.UNAVAILABLE})


def _outcome(status: int, redirected: BffError | None) -> Outcome:
    if status >= HTTPStatus.INTERNAL_SERVER_ERROR or (redirected is not None and redirected.kind in FAILED_KINDS):
        return Outcome.FAILED
    return Outcome.REJECTED if status >= HTTPStatus.BAD_REQUEST or redirected is not None else Outcome.SUCCEEDED


def _problem_code(response: Response[str]) -> str | None:
    if response.content_type != PROBLEM_MEDIA_TYPE or not isinstance(response.body, str):
        return None
    code = json.loads(response.body).get("code")
    return code if isinstance(code, str) else None


def _operation(method: str, route: str, error_code: str | None) -> str:
    return f"{method} {UNMATCHED_ROUTE if error_code == ProblemCode.ROUTE_NOT_FOUND else route}"


def _guarded(app: APIGatewayHttpResolver, next_middleware: NextMiddleware) -> Response[str]:
    request_id = app.current_event.request_context.request_id
    try:
        return next_middleware(app)
    except BffError as error:
        return problem_response(error, request_id)
    except Exception:
        return problem_response(BffError(ProblemCode.INTERNAL_ERROR, ErrorKind.UNEXPECTED), request_id)


def request_middleware(logger: StructuredLogger) -> Middleware:
    def middleware(app: APIGatewayHttpResolver, next_middleware: NextMiddleware) -> Response[str]:
        started = time.monotonic()
        event = app.current_event
        logger.bind_request(event.request_context.request_id, event.headers.get("traceparent"))
        route = app.request.route
        response = _guarded(app, next_middleware)
        stored = app.context.get(REDIRECTED_ERROR_CONTEXT)
        redirected = stored if isinstance(stored, BffError) else None
        error_code = _problem_code(response) or (redirected.code if redirected else None)
        logger.record(
            LogEvent(
                operation=_operation(event.request_context.http.method, route, error_code),
                outcome=_outcome(response.status_code, redirected),
                duration_ms=int((time.monotonic() - started) * 1000),
                error_code=error_code,
            )
        )
        return response

    return middleware
