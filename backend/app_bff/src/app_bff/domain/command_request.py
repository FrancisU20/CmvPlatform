from collections.abc import Mapping
from dataclasses import dataclass

from app_bff.domain.json_value import JsonValue


@dataclass(frozen=True)
class CommandRequest:
    method: str
    route_template: str
    path_parameters: Mapping[str, str]
    body: JsonValue
