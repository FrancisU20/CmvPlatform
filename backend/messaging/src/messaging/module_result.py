from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.json_value import JsonValue
from messaging.message_fields import mapping, text
from messaging.result_outcome import ResultOutcome
from messaging.result_problem import ResultProblem

RESULT_VERSION: Final = 1
OUTCOME_FIELD: Final = "outcome"


@dataclass(frozen=True)
class ModuleResult:
    outcome: ResultOutcome
    body: Mapping[str, JsonValue] | None
    problem: ResultProblem | None

    @classmethod
    def succeeded(cls, body: Mapping[str, JsonValue]) -> ModuleResult:
        return cls(ResultOutcome.SUCCEEDED, body, None)

    @classmethod
    def accepted(cls, body: Mapping[str, JsonValue]) -> ModuleResult:
        return cls(ResultOutcome.ACCEPTED, body, None)

    @classmethod
    def failed(cls, code: str, kind: str) -> ModuleResult:
        return cls(ResultOutcome.FAILED, None, ResultProblem(code, kind))

    @classmethod
    def read(cls, message: Mapping[str, JsonValue]) -> ModuleResult:
        if message.get("version") != RESULT_VERSION:
            raise InvocationRejectedError("version")
        try:
            outcome = ResultOutcome(str(message.get(OUTCOME_FIELD)))
        except ValueError as error:
            raise InvocationRejectedError(OUTCOME_FIELD) from error
        if outcome is ResultOutcome.FAILED:
            problem = mapping(message, "problem")
            return cls.failed(text(problem, "code"), text(problem, "kind"))
        return cls(outcome, mapping(message, "body"), None)

    def to_message(self) -> dict[str, JsonValue]:
        problem: JsonValue = None if self.problem is None else {"code": self.problem.code, "kind": self.problem.kind}
        return {
            "version": RESULT_VERSION,
            OUTCOME_FIELD: self.outcome.value,
            "body": None if self.body is None else dict(self.body),
            "problem": problem,
        }
