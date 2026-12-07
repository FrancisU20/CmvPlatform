from dataclasses import dataclass


@dataclass(frozen=True)
class WebIdentityClaims:
    account_id: str
    authenticated_at: int
