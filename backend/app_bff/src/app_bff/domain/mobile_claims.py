from dataclasses import dataclass


@dataclass(frozen=True)
class MobileClaims:
    subject: str
    client_id: str
    token_use: str
    issued_at: int
    expires_at: int
