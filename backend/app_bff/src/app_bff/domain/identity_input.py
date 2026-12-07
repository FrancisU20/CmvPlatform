from dataclasses import dataclass, field


@dataclass(frozen=True)
class IdentityInput:
    email: str = field(repr=False)
    password: str = field(default="", repr=False)
    code: str = field(default="", repr=False)
