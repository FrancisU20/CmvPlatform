import re
from dataclasses import dataclass
from typing import Final

from observability.outcome import Outcome

ERROR_CODE_PATTERN: Final = re.compile(r"^[A-Z][A-Z0-9_]{2,60}$")


@dataclass(frozen=True)
class LogEvent:
    operation: str
    outcome: Outcome
    duration_ms: int
    error_code: str | None = None
    event_id: str | None = None
    origin_request_id: str | None = None

    def __post_init__(self) -> None:
        if self.error_code is not None and not ERROR_CODE_PATTERN.fullmatch(self.error_code):
            raise ValueError("error_code must be an UPPER_SNAKE_CASE code, never a raw message")
