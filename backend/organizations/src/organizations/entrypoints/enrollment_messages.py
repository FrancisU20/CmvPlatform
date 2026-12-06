import json
import time
from collections.abc import Mapping
from typing import Final

from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.json_value import JsonValue
from messaging.message_fields import identifier, mapping, optional_text, text
from observability.log_event import LogEvent
from observability.outcome import Outcome
from observability.structured_logger import StructuredLogger

from organizations.application.advance_enrollment import AdvanceEnrollment
from organizations.application.enrollment_stalled_error import EnrollmentStalledError
from organizations.application.enrollment_step import EnrollmentStep
from organizations.application.people_unavailable_error import PeopleUnavailableError
from organizations.application.process_trace import ProcessTrace

OPERATION: Final = "AdvanceEnrollment"
RETRY_CODE: Final = "ENROLLMENT_RETRY"
UNREADABLE_CODE: Final = "MESSAGE_UNREADABLE"
FAILURE_CODES: Final[Mapping[type[Exception], str]] = {
    PeopleUnavailableError: "PEOPLE_UNAVAILABLE",
    EnrollmentStalledError: "ENROLLMENT_STALLED",
}

type QueueRecord = Mapping[str, JsonValue]


class EnrollmentMessages:
    def __init__(self, advance: AdvanceEnrollment, logger: StructuredLogger) -> None:
        self._advance = advance
        self._logger = logger

    def handle(self, records: list[QueueRecord]) -> dict[str, JsonValue]:
        failures: list[JsonValue] = [
            {"itemIdentifier": message_id}
            for message_id in (self._process(record) for record in records)
            if message_id is not None
        ]
        return {"batchItemFailures": failures}

    def _process(self, record: QueueRecord) -> str | None:
        started = time.monotonic()
        message_id = text(record, "messageId")
        try:
            event = json.loads(text(record, "body"))
            payload = mapping(event, "payload")
            step = EnrollmentStep(
                identifier(payload, "tenantId"),
                identifier(payload, "accountId"),
                identifier(payload, "processReference"),
            )
            trace = ProcessTrace(text(event, "originRequestId"), optional_text(event, "traceparent"))
        except InvocationRejectedError, ValueError:
            self._record(Outcome.FAILED, started, UNREADABLE_CODE)
            return message_id
        self._logger.bind_request(trace.request_id, trace.traceparent)
        try:
            self._advance.execute(step, trace)
        except Exception as error:
            self._record(Outcome.FAILED, started, FAILURE_CODES.get(type(error), RETRY_CODE))
            return message_id
        self._record(Outcome.SUCCEEDED, started, None)
        return None

    def _record(self, outcome: Outcome, started: float, error_code: str | None) -> None:
        elapsed = int((time.monotonic() - started) * 1000)
        self._logger.record(LogEvent(OPERATION, outcome, elapsed, error_code=error_code))
