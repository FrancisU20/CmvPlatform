from app_bff.application.login_redirect import LoginRedirect
from app_bff.application.ports.clock import Clock
from app_bff.application.ports.identity_provider import IdentityProvider
from app_bff.application.ports.login_transaction_repository import LoginTransactionRepository
from app_bff.application.ports.secret_source import SecretSource
from app_bff.application.ports.value_sealer import ValueSealer
from app_bff.domain.login_secrets import LoginSecrets
from app_bff.domain.login_transaction import LoginTransaction
from app_bff.domain.pkce import code_challenge
from app_bff.domain.secret_digest import secret_digest
from app_bff.domain.session_policy import LOGIN_TRANSACTION_SECONDS


class StartWebLogin:
    def __init__(
        self,
        transactions: LoginTransactionRepository,
        identity: IdentityProvider,
        sealer: ValueSealer,
        secrets: SecretSource,
        clock: Clock,
    ) -> None:
        self._transactions = transactions
        self._identity = identity
        self._sealer = sealer
        self._secrets = secrets
        self._clock = clock

    def execute(self) -> LoginRedirect:
        state = self._secrets.new_secret()
        binder = self._secrets.new_secret()
        login_secrets = LoginSecrets(self._secrets.new_secret(), self._secrets.new_secret())
        state_hash = secret_digest(state)
        self._transactions.save(
            LoginTransaction(
                state_hash=state_hash,
                binder_hash=secret_digest(binder),
                sealed_secrets=self._sealer.seal(login_secrets.to_bytes(), state_hash.encode()),
                expires_at=self._clock.now() + LOGIN_TRANSACTION_SECONDS,
            )
        )
        location = self._identity.authorization_url(
            state, login_secrets.nonce, code_challenge(login_secrets.code_verifier)
        )
        return LoginRedirect(location=location, binder=binder)
