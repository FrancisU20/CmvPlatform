from collections.abc import Mapping
from dataclasses import dataclass

from messaging.invocation_grant import InvocationGrant, read_grants
from messaging.json_value import JsonValue
from messaging.message_fields import identifier, optional_identifier


@dataclass(frozen=True)
class InvocationContext:
    account_id: str
    tenant_id: str | None
    person_id: str | None
    site_id: str | None
    grants: tuple[InvocationGrant, ...]

    @classmethod
    def read(cls, context: Mapping[str, JsonValue]) -> InvocationContext:
        return cls(
            account_id=identifier(context, "accountId"),
            tenant_id=optional_identifier(context, "tenantId"),
            person_id=optional_identifier(context, "personId"),
            site_id=optional_identifier(context, "siteId"),
            grants=read_grants(context),
        )

    def to_message(self) -> dict[str, JsonValue]:
        return {
            "accountId": self.account_id,
            "tenantId": self.tenant_id,
            "personId": self.person_id,
            "siteId": self.site_id,
            "grants": [grant.to_message() for grant in self.grants],
        }
