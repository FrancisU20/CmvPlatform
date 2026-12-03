from enum import StrEnum


class LogField(StrEnum):
    TIMESTAMP = "timestamp"
    LEVEL = "level"
    SERVICE = "service"
    ENVIRONMENT = "environment"
    OPERATION = "operation"
    REQUEST_ID = "requestId"
    OUTCOME = "outcome"
    DURATION_MS = "durationMs"
    ERROR_CODE = "errorCode"
    TRACE_ID = "traceId"
    EVENT_ID = "eventId"
    ORIGIN_REQUEST_ID = "originRequestId"
