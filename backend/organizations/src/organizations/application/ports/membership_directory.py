from typing import Protocol

from organizations.domain.grant import Grant
from organizations.domain.membership import Membership


class MembershipDirectory(Protocol):
    def find(self, tenant_id: str, person_id: str) -> Membership | None: ...

    def grants(self, tenant_id: str, person_id: str) -> tuple[Grant, ...]: ...
