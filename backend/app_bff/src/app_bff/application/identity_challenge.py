from dataclasses import dataclass, field


@dataclass(frozen=True)
class IdentityChallenge:
    binder: str = field(repr=False)
    csrf_token: str = field(repr=False)
