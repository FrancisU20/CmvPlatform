import json
import time
from collections.abc import Callable
from http import HTTPStatus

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


def _outcome(status: int) -> Outcome:
    if status >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return Outcome.FAILED
    return Outcome.REJECTED if status >= HTTPStatus.BAD_REQUEST else Outcome.SUCCEEDED


def _error_code(response: Response[str]) -> str | None:
    if response.content_type != PROBLEM_MEDIA_TYPE or not isinstance(response.body, str):
        return None
    code = json.loads(response.body).get("code")
    return code if isinstance(code, str) else None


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
        response = _guarded(app, next_middleware)
        logger.record(
            LogEvent(
                operation=f"{event.request_context.http.method} {event.request_context.route_key}",
                outcome=_outcome(response.status_code),
                duration_ms=int((time.monotonic() - started) * 1000),
                error_code=_error_code(response),
            )
        )
        return response

    return middleware
