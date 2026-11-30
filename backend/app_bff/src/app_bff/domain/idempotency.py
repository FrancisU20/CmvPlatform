from dataclasses import dataclass


@dataclass(frozen=True)
class Idempotency:
    key: str
    fingerprint: str
