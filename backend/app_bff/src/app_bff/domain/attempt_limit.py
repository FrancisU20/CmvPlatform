from dataclasses import dataclass


@dataclass(frozen=True)
class AttemptLimit:
    maximum: int
    window_seconds: int
