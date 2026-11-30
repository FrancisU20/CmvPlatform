from dataclasses import dataclass, replace

from app_bff.domain.sealed_value import SealedValue
from app_bff.domain.session_policy import REFRESH_WINDOW_SECONDS


@dataclass(frozen=True)
class WebSession:
    session_hash: str
    account_id: str
    sealed_tokens: SealedValue
    created_at: int
    expires_at: int
    access_expires_at: int
    version: int

    def expired(self, now: int) -> bool:
        return now >= self.expires_at

    def refresh_due(self, now: int) -> bool:
        return now >= self.access_expires_at - REFRESH_WINDOW_SECONDS

    def access_valid(self, now: int) -> bool:
        return now < self.access_expires_at

    def refreshed(self, sealed_tokens: SealedValue, access_expires_at: int) -> WebSession:
        return replace(self, sealed_tokens=sealed_tokens, access_expires_at=access_expires_at, version=self.version + 1)
