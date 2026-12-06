import io
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from messaging.json_value import JsonValue

type InvocationHandler = Callable[[dict[str, JsonValue]], Mapping[str, JsonValue]]


@dataclass
class InProcessLambda:
    functions: dict[str, InvocationHandler] = field(default_factory=dict)
    unavailable: set[str] = field(default_factory=set)

    def invoke(self, FunctionName: str, Payload: bytes) -> dict[str, object]:  # noqa: N803
        if FunctionName in self.unavailable:
            return {"FunctionError": "Unhandled", "Payload": io.BytesIO(b"{}")}
        result = self.functions[FunctionName](json.loads(Payload))
        return {"Payload": io.BytesIO(json.dumps(result).encode("utf-8"))}
