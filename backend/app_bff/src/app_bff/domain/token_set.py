import json
from dataclasses import dataclass


@dataclass(frozen=True)
class TokenSet:
    access_token: str
    id_token: str
    refresh_token: str
    access_expires_at: int

    def to_bytes(self) -> bytes:
        return json.dumps(
            {"access": self.access_token, "id": self.id_token, "refresh": self.refresh_token},
            separators=(",", ":"),
        ).encode()

    @classmethod
    def from_bytes(cls, payload: bytes, access_expires_at: int) -> TokenSet:
        tokens: dict[str, str] = json.loads(payload)
        return cls(tokens["access"], tokens["id"], tokens["refresh"], access_expires_at)
