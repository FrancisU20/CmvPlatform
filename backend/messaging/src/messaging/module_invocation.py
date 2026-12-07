import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from messaging.invocation_context import InvocationContext
from messaging.invocation_idempotency import InvocationIdempotency
from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.json_value import JsonValue
from messaging.message_fields import mapping, optional_text, text

INVOCATION_VERSION: Final = 1
OPERATION_PATTERN: Final = re.compile(r"^[A-Z][A-Za-z]{2,80}$")
IDEMPOTENCY_FIELD: Final = "idempotency"


@dataclass(frozen=True)
class ModuleInvocation:
    operation: str
    request_id: str
    traceparent: str | None
    context: InvocationContext
    idempotency: InvocationIdempotency | None
    payload: Mapping[str, JsonValue]

    @classmethod
    def read(cls, message: Mapping[str, JsonValue]) -> ModuleInvocation:
        if message.get("version") != INVOCATION_VERSION:
            raise InvocationRejectedError("version")
        operation = text(message, "operation")
        if not OPERATION_PATTERN.fullmatch(operation):
            raise InvocationRejectedError("operation")
        idempotency = message.get(IDEMPOTENCY_FIELD)
        return cls(
            operation=operation,
            request_id=text(message, "requestId"),
            traceparent=optional_text(message, "traceparent"),
            context=InvocationContext.read(mapping(message, "context")),
            idempotency=None
            if idempotency is None
            else InvocationIdempotency.read(mapping(message, IDEMPOTENCY_FIELD)),
            payload=mapping(message, "payload"),
        )

    def to_message(self) -> dict[str, JsonValue]:
        return {
            "version": INVOCATION_VERSION,
            "operation": self.operation,
            "requestId": self.request_id,
            "traceparent": self.traceparent,
            "context": self.context.to_message(),
            IDEMPOTENCY_FIELD: None if self.idempotency is None else self.idempotency.to_message(),
            "payload": dict(self.payload),
        }
