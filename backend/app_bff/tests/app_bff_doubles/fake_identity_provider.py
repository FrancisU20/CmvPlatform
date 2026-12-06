import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass, field

from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.domain.token_set import TokenSet

from app_bff_doubles.mutable_clock import MutableClock

ACCESS_LIFETIME = 600
AUTHORIZE_URL = "https://login.cmv.test/oauth2/authorize"
LOGOUT_URL = "https://login.cmv.test/logout"


@dataclass
class FakeIdentityProvider:
    clock: MutableClock
    issued_nonce: str = ""
    code_verifiers: list[str] = field(default_factory=list)
    refresh_calls: int = 0
    revoked_tokens: list[str] = field(default_factory=list)
    signed_out_accounts: list[str] = field(default_factory=list)
    on_refresh: Callable[[], None] = lambda: None
    unavailable: bool = False

    def authorization_url(self, state: str, nonce: str, code_challenge: str) -> str:
        self.issued_nonce = nonce
        query = urllib.parse.urlencode({"state": state, "code_challenge": code_challenge})
        return f"{AUTHORIZE_URL}?{query}"

    def exchange_code(self, code: str, code_verifier: str) -> TokenSet:
        self.code_verifiers.append(code_verifier)
        if self.unavailable:
            raise IdentityUnavailableError
        return self._tokens(f"synthetic-{code}")

    def refresh(self, tokens: TokenSet) -> TokenSet:
        self.refresh_calls += 1
        self.on_refresh()
        if self.unavailable:
            raise IdentityUnavailableError
        return self._tokens(f"{tokens.refresh_token}-renewed")

    def revoke(self, refresh_token: str) -> None:
        self.revoked_tokens.append(refresh_token)

    def sign_out_everywhere(self, account_id: str) -> None:
        self.signed_out_accounts.append(account_id)

    def logout_url(self) -> str:
        return LOGOUT_URL

    def _tokens(self, prefix: str) -> TokenSet:
        return TokenSet(
            access_token=f"{prefix}-access-jwt",
            id_token=f"{prefix}-id-jwt",
            refresh_token=f"{prefix}-refresh",
            access_expires_at=self.clock.now() + ACCESS_LIFETIME,
        )
