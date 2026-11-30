from dataclasses import dataclass


@dataclass(frozen=True)
class SessionGrant:
    cookie_secret: str
    location: str
    max_age_seconds: int
