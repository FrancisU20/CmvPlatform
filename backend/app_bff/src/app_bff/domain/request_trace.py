from dataclasses import dataclass


@dataclass(frozen=True)
class RequestTrace:
    request_id: str
    traceparent: str | None
