from dataclasses import dataclass


@dataclass(frozen=True)
class WebSessionView:
    csrf_token: str
    expires_at: int
