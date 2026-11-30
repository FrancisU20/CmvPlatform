from dataclasses import dataclass


@dataclass(frozen=True)
class WebMutation:
    cookie_secret: str | None
    origin: str | None
    csrf_token: str | None
