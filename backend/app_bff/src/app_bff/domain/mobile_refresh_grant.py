import json
from dataclasses import astuple, dataclass, field


@dataclass(frozen=True)
class MobileRefreshGrant:
    account_id: str
    family: str
    authenticated_at: int
    expires_at: int
    refresh_token: str = field(repr=False)

    def to_bytes(self) -> bytes:
        return json.dumps(astuple(self), separators=(",", ":")).encode()

    @classmethod
    def from_bytes(cls, payload: bytes) -> MobileRefreshGrant:
        account_id, family, authenticated_at, expires_at, refresh_token = json.loads(payload)
        return cls(account_id, family, authenticated_at, expires_at, refresh_token)
