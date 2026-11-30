import io
import json
import logging

import pytest
from observability.allowlist_formatter import AllowlistFormatter
from observability.log_event import LogEvent
from observability.outcome import Outcome
from observability.structured_logger import StructuredLogger

SENSITIVE_VALUES = ("persona@ejemplo.test", "Bearer synthetic-token", "0000000017", "2010-04-03")


def test_format_sensitive_extras_dropped() -> None:
    record = logging.makeLogRecord(
        {
            "msg": "Bearer synthetic-token",
            "levelname": "INFO",
            "operation": "AcceptInvitation",
            "email": "persona@ejemplo.test",
            "documentNumber": "0000000017",
            "birthDate": "2010-04-03",
        }
    )

    line = AllowlistFormatter().format(record)

    assert json.loads(line)["operation"] == "AcceptInvitation"
    assert not any(value in line for value in SENSITIVE_VALUES)


def test_record_bound_request_writes_correlated_event() -> None:
    stream = io.StringIO()
    logger = StructuredLogger(service="households", environment="dev", stream=stream)
    logger.bind_request(request_id="synthetic-request-1")

    event = LogEvent(
        operation="AcceptInvitation", outcome=Outcome.FAILED, duration_ms=12, error_code="PROVIDER_REJECTED"
    )

    logger.record(event)

    entry = json.loads(stream.getvalue())
    assert {key: entry[key] for key in ("service", "environment", "requestId", "outcome", "durationMs", "level")} == {
        "service": "households",
        "environment": "dev",
        "requestId": "synthetic-request-1",
        "outcome": "failed",
        "durationMs": 12,
        "level": "ERROR",
    }


def test_log_event_raw_message_as_error_code_rejected() -> None:
    with pytest.raises(ValueError, match="UPPER_SNAKE_CASE"):
        LogEvent(operation="SendEmail", outcome=Outcome.FAILED, duration_ms=5, error_code="invalid email x@y.test")
