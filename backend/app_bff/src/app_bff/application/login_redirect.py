from dataclasses import dataclass


@dataclass(frozen=True)
class LoginRedirect:
    location: str
    binder: str
