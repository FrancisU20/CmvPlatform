from collections.abc import Mapping
from dataclasses import dataclass, field

from app_bff.domain.idempotency import Idempotency
from app_bff.domain.json_value import JsonValue
from app_bff.domain.request_trace import RequestTrace
from app_bff.domain.tenant_operation import TenantOperation


@dataclass(frozen=True)
class TenantRequest:
    operation: TenantOperation
    account_id: str
    tenant_id: str
    trace: RequestTrace
    site_id: str | None = None
    idempotency: Idempotency | None = None
    payload: Mapping[str, JsonValue] = field(default_factory=dict)
