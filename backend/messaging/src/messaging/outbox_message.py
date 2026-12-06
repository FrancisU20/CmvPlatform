from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from messaging.invocation_rejected_error import InvocationRejectedError

STRING_TYPE: Final = "S"

type StreamImage = Mapping[str, Mapping[str, str]]


def _string(image: StreamImage, field: str) -> str:
    value = image.get(field, {}).get(STRING_TYPE)
    if not value:
        raise InvocationRejectedError(field)
    return value


@dataclass(frozen=True)
class OutboxMessage:
    event_id: str
    body: str
    origin_request_id: str
    traceparent: str | None

    @classmethod
    def read(cls, image: StreamImage) -> OutboxMessage:
        return cls(
            event_id=_string(image, "eventId"),
            body=_string(image, "message"),
            origin_request_id=_string(image, "originRequestId"),
            traceparent=image.get("traceparent", {}).get(STRING_TYPE),
        )

    def attributes(self) -> dict[str, str]:
        present = {"eventId": self.event_id, "originRequestId": self.origin_request_id, "traceparent": self.traceparent}
        return {name: value for name, value in present.items() if value}
