import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.json_value import JsonValue
from messaging.message_fields import identifier, text

FINGERPRINT_PATTERN: Final = re.compile(r"^[0-9a-f]{64}$")
FINGERPRINT_FIELD: Final = "fingerprint"


@dataclass(frozen=True)
class InvocationIdempotency:
    key: str
    fingerprint: str

    @classmethod
    def read(cls, idempotency: Mapping[str, JsonValue]) -> InvocationIdempotency:
        fingerprint = text(idempotency, FINGERPRINT_FIELD)
        if not FINGERPRINT_PATTERN.fullmatch(fingerprint):
            raise InvocationRejectedError(FINGERPRINT_FIELD)
        return cls(key=identifier(idempotency, "key"), fingerprint=fingerprint)

    def to_message(self) -> dict[str, JsonValue]:
        return {"key": self.key, FINGERPRINT_FIELD: self.fingerprint}
