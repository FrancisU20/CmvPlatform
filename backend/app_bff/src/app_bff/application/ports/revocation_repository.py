from typing import Protocol


class RevocationRepository(Protocol):
    def revoked_before(self, account_id: str) -> int | None: ...

    def raise_revoked_before(self, account_id: str, revoked_before: int, expires_at: int) -> None: ...
