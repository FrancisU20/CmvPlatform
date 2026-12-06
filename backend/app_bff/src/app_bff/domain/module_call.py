from collections.abc import Mapping
from dataclasses import dataclass

from app_bff.domain.idempotency import Idempotency
from app_bff.domain.json_value import JsonValue
from app_bff.domain.request_context import RequestContext
from app_bff.domain.request_trace import RequestTrace


@dataclass(frozen=True)
class ModuleCall:
    operation: str
    trace: RequestTrace
    context: RequestContext
    idempotency: Idempotency | None
    payload: Mapping[str, JsonValue]
