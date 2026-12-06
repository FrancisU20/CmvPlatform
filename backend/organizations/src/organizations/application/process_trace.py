from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessTrace:
    request_id: str
    traceparent: str | None
