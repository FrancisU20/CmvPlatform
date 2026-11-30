from typing import IO, Final

from aws_lambda_powertools import Logger

from observability.allowlist_formatter import AllowlistFormatter
from observability.log_event import LogEvent
from observability.log_field import LogField
from observability.outcome import Outcome

DEFAULT_LEVEL: Final = "INFO"


class StructuredLogger:
    def __init__(self, service: str, environment: str, stream: IO[str] | None = None) -> None:
        self._logger = Logger(
            service=service, level=DEFAULT_LEVEL, logger_formatter=AllowlistFormatter(), stream=stream
        )
        self._logger.append_keys(**{LogField.ENVIRONMENT: environment})

    def bind_request(self, request_id: str, trace_id: str | None = None) -> None:
        self._logger.append_keys(**{LogField.REQUEST_ID: request_id, LogField.TRACE_ID: trace_id})

    def record(self, event: LogEvent) -> None:
        fields: dict[str, object] = {
            LogField.OPERATION: event.operation,
            LogField.OUTCOME: event.outcome,
            LogField.DURATION_MS: event.duration_ms,
            LogField.ERROR_CODE: event.error_code,
            LogField.EVENT_ID: event.event_id,
            LogField.ORIGIN_REQUEST_ID: event.origin_request_id,
        }
        log = self._logger.error if event.outcome is Outcome.FAILED else self._logger.info
        log(event.operation, extra=fields)
