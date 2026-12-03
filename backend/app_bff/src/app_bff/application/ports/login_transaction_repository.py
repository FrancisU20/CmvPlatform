from typing import Protocol

from app_bff.domain.login_transaction import LoginTransaction


class LoginTransactionRepository(Protocol):
    def save(self, transaction: LoginTransaction) -> None: ...

    def take(self, state_hash: str) -> LoginTransaction | None: ...
