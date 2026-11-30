from dataclasses import dataclass

from observability.outcome import Outcome


@dataclass(frozen=True)
class LogEvent:
    operation: str
    outcome: Outcome
    duration_ms: int
    error_code: str | None = None
    event_id: str | None = None
    origin_request_id: str | None = None
