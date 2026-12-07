from typing import Protocol


class MobileFamilyRepository(Protocol):
    def family_revoked(self, family: str, now: int) -> bool: ...

    def revoke_family(self, family: str, expires_at: int) -> None: ...
