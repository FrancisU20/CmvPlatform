from dataclasses import dataclass

from app_bff.domain.sealed_value import SealedValue


@dataclass(frozen=True)
class LoginTransaction:
    state_hash: str
    binder_hash: str
    sealed_secrets: SealedValue
    expires_at: int
