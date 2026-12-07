from collections.abc import Mapping
from dataclasses import dataclass

from app_bff.domain.json_value import JsonValue


@dataclass(frozen=True)
class ModuleReply:
    accepted: bool
    body: Mapping[str, JsonValue]
