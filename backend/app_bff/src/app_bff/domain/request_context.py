from dataclasses import dataclass

from app_bff.domain.json_value import JsonValue


@dataclass(frozen=True)
class RequestContext:
    account_id: str
    tenant_id: str
    person_id: str | None
    site_id: str | None
    grants: tuple[JsonValue, ...]

    @classmethod
    def account_only(cls, account_id: str, tenant_id: str) -> RequestContext:
        return cls(account_id, tenant_id, None, None, ())
