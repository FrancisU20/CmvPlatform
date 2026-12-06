import time
from collections.abc import Callable, Mapping
from typing import Final

from observability.log_event import LogEvent
from observability.outcome import Outcome
from observability.structured_logger import StructuredLogger

from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.json_value import JsonValue
from messaging.module_invocation import ModuleInvocation
from messaging.module_result import ModuleResult

UNREADABLE_OPERATION: Final = "UNREADABLE"
REQUEST_INVALID: Final = "REQUEST_INVALID"
INTERNAL_ERROR: Final = "INTERNAL_ERROR"
VALIDATION_KIND: Final = "Validation"
UNEXPECTED_KIND: Final = "Unexpected"
FAILED_KINDS: Final = frozenset({UNEXPECTED_KIND, "Unavailable"})

type Dispatch = Callable[[ModuleInvocation], ModuleResult]


def _elapsed_ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)


class InvocationEndpoint:
    def __init__(self, dispatch: Dispatch, logger: StructuredLogger) -> None:
        self._dispatch = dispatch
        self._logger = logger

    def handle(self, message: Mapping[str, JsonValue]) -> dict[str, JsonValue]:
        started = time.monotonic()
        try:
            invocation = ModuleInvocation.read(message)
        except InvocationRejectedError:
            return self._finish(UNREADABLE_OPERATION, ModuleResult.failed(REQUEST_INVALID, VALIDATION_KIND), started)
        self._logger.bind_request(invocation.request_id, invocation.traceparent)
        try:
            result = self._dispatch(invocation)
        except InvocationRejectedError:
            result = ModuleResult.failed(REQUEST_INVALID, VALIDATION_KIND)
        except Exception:
            result = ModuleResult.failed(INTERNAL_ERROR, UNEXPECTED_KIND)
        return self._finish(invocation.operation, result, started)

    def _finish(self, operation: str, result: ModuleResult, started: float) -> dict[str, JsonValue]:
        problem = result.problem
        outcome = Outcome.SUCCEEDED
        if problem is not None:
            outcome = Outcome.FAILED if problem.kind in FAILED_KINDS else Outcome.REJECTED
        self._logger.record(
            LogEvent(operation, outcome, _elapsed_ms(started), error_code=None if problem is None else problem.code)
        )
        return result.to_message()
