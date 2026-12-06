import time
from collections.abc import Mapping
from typing import Final

from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.json_value import JsonValue
from messaging.module_invocation import ModuleInvocation
from messaging.module_result import ModuleResult
from observability.log_event import LogEvent
from observability.outcome import Outcome
from observability.structured_logger import StructuredLogger

from people.domain.people_problem import PeopleProblem
from people.domain.problem_kind import ProblemKind
from people.entrypoints.operation_dispatcher import OperationDispatcher

UNREADABLE_OPERATION: Final = "UNREADABLE"
OUTCOMES_BY_KIND: Final = {ProblemKind.UNEXPECTED.value: Outcome.FAILED}


def _elapsed_ms(started: float) -> int:
    return int((time.monotonic() - started) * 1000)


class InvocationHandler:
    def __init__(self, dispatcher: OperationDispatcher, logger: StructuredLogger) -> None:
        self._dispatcher = dispatcher
        self._logger = logger

    def handle(self, message: Mapping[str, JsonValue]) -> dict[str, JsonValue]:
        started = time.monotonic()
        try:
            invocation = ModuleInvocation.read(message)
        except InvocationRejectedError:
            return self._finish(
                UNREADABLE_OPERATION,
                ModuleResult.failed(PeopleProblem.REQUEST_INVALID, ProblemKind.VALIDATION),
                started,
            )
        self._logger.bind_request(invocation.request_id, invocation.traceparent)
        try:
            result = self._dispatcher.dispatch(invocation)
        except Exception:
            result = ModuleResult.failed(PeopleProblem.INTERNAL_ERROR, ProblemKind.UNEXPECTED)
        return self._finish(invocation.operation, result, started)

    def _finish(self, operation: str, result: ModuleResult, started: float) -> dict[str, JsonValue]:
        problem = result.problem
        outcome = Outcome.SUCCEEDED if problem is None else OUTCOMES_BY_KIND.get(problem.kind, Outcome.REJECTED)
        self._logger.record(
            LogEvent(operation, outcome, _elapsed_ms(started), error_code=None if problem is None else problem.code)
        )
        return result.to_message()
