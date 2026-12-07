from dataclasses import dataclass


@dataclass(frozen=True)
class SessionGrant:
    cookie_secret: str
    max_age_seconds: int
