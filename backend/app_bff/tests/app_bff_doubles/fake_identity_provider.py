from collections.abc import Callable
from dataclasses import dataclass, field

from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.domain.token_set import TokenSet

from app_bff_doubles.mutable_clock import MutableClock

ACCESS_LIFETIME = 600


@dataclass
class FakeIdentityProvider:
    clock: MutableClock
    refresh_calls: int = 0
    revoked_tokens: list[str] = field(default_factory=list)
    signed_out_accounts: list[str] = field(default_factory=list)
    on_refresh: Callable[[], None] = lambda: None
    unavailable: bool = False

    def register(self, email: str, password: str) -> None:
        self._reject_or_accept(email)

    def confirm(self, email: str, code: str) -> None:
        self._reject_or_accept(email)

    def resend(self, email: str) -> None:
        self._reject_or_accept(email)

    def request_password_reset(self, email: str) -> None:
        self._reject_or_accept(email)

    def reset_password(self, email: str, code: str, password: str) -> None:
        self._reject_or_accept(email)

    def login(self, email: str, password: str) -> TokenSet:
        self._reject_or_accept(email)
        return self._tokens(f"synthetic-{password}")

    def refresh(self, refresh_token: str) -> TokenSet:
        self.refresh_calls += 1
        self.on_refresh()
        if self.unavailable:
            raise IdentityUnavailableError
        return self._tokens(f"{refresh_token}-renewed")

    def revoke(self, refresh_token: str) -> None:
        self.revoked_tokens.append(refresh_token)

    def sign_out_everywhere(self, account_id: str) -> None:
        self.signed_out_accounts.append(account_id)

    def _reject_or_accept(self, email: str) -> None:
        if self.unavailable:
            raise IdentityUnavailableError
        if email.startswith("rejected"):
            raise IdentityRejectedError

    def _tokens(self, prefix: str) -> TokenSet:
        return TokenSet(
            access_token=f"{prefix}-access-jwt",
            id_token=f"{prefix}-id-jwt",
            refresh_token=f"{prefix}-refresh",
            access_expires_at=self.clock.now() + ACCESS_LIFETIME,
        )
