from dataclasses import dataclass, field


@dataclass(frozen=True)
class MobileSessionView:
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    expires_at: int
