from collections.abc import Mapping
from dataclasses import dataclass

from app_bff.domain.json_value import JsonValue
from app_bff.domain.request_context import RequestContext


@dataclass(frozen=True)
class ResolvedMembership:
    context: RequestContext
    membership: Mapping[str, JsonValue]
