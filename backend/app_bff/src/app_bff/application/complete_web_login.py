import hmac
import urllib.parse
from dataclasses import dataclass
from typing import Final

from app_bff.application.bff_errors import identity_unavailable, login_rejected
from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.application.ports.clock import Clock
from app_bff.application.ports.id_token_verifier import IdTokenVerifier
from app_bff.application.ports.identity_provider import IdentityProvider
from app_bff.application.ports.login_transaction_repository import LoginTransactionRepository
from app_bff.application.ports.secret_source import SecretSource
from app_bff.application.ports.session_repository import SessionRepository
from app_bff.application.ports.value_sealer import ValueSealer
from app_bff.application.sealed_value_rejected import SealedValueRejectedError
from app_bff.application.session_grant import SessionGrant
from app_bff.application.web_settings import WebSettings
from app_bff.domain.login_secrets import LoginSecrets
from app_bff.domain.login_transaction import LoginTransaction
from app_bff.domain.secret_digest import secret_digest
from app_bff.domain.session_policy import SESSION_LIFETIME_SECONDS
from app_bff.domain.token_set import TokenSet
from app_bff.domain.web_session import WebSession

LOGIN_ERROR_PARAMETER: Final = "loginError"


@dataclass(frozen=True)
class CompleteWebLoginDependencies:
    transactions: LoginTransactionRepository
    sessions: SessionRepository
    identity: IdentityProvider
    verifier: IdTokenVerifier
    sealer: ValueSealer
    secrets: SecretSource
    clock: Clock
    settings: WebSettings


class CompleteWebLogin:
    def __init__(self, dependencies: CompleteWebLoginDependencies) -> None:
        self._deps = dependencies

    def execute(self, code: str, state: str, binder: str | None) -> SessionGrant:
        transaction = self._valid_transaction(state, binder)
        try:
            sealed = self._deps.sealer.unseal(transaction.sealed_secrets, transaction.state_hash.encode())
        except SealedValueRejectedError as error:
            raise login_rejected() from error
        login_secrets = LoginSecrets.from_bytes(sealed)
        tokens = self._exchange(code, login_secrets.code_verifier)
        try:
            account_id = self._deps.verifier.account_id(tokens.id_token, login_secrets.nonce)
        except IdentityRejectedError as error:
            raise login_rejected() from error
        return self._open_session(account_id, tokens)

    def failure_location(self, problem_code: str) -> str:
        query = urllib.parse.urlencode({LOGIN_ERROR_PARAMETER: problem_code})
        return f"{self._app_location()}?{query}"

    def _app_location(self) -> str:
        return f"{self._deps.settings.app_origin}{self._deps.settings.post_login_path}"

    def _valid_transaction(self, state: str, binder: str | None) -> LoginTransaction:
        transaction = self._deps.transactions.take(secret_digest(state))
        now = self._deps.clock.now()
        if transaction is None or binder is None or transaction.expires_at <= now:
            raise login_rejected()
        if not hmac.compare_digest(transaction.binder_hash, secret_digest(binder)):
            raise login_rejected()
        return transaction

    def _exchange(self, code: str, code_verifier: str) -> TokenSet:
        try:
            return self._deps.identity.exchange_code(code, code_verifier)
        except IdentityRejectedError as error:
            raise login_rejected() from error
        except IdentityUnavailableError as error:
            raise identity_unavailable() from error

    def _open_session(self, account_id: str, tokens: TokenSet) -> SessionGrant:
        cookie_secret = self._deps.secrets.new_secret()
        session_hash = secret_digest(cookie_secret)
        now = self._deps.clock.now()
        self._deps.sessions.create(
            WebSession(
                session_hash=session_hash,
                account_id=account_id,
                sealed_tokens=self._deps.sealer.seal(tokens.to_bytes(), session_hash.encode()),
                created_at=now,
                expires_at=now + SESSION_LIFETIME_SECONDS,
                access_expires_at=tokens.access_expires_at,
                version=1,
            )
        )
        return SessionGrant(cookie_secret, self._app_location(), SESSION_LIFETIME_SECONDS)
