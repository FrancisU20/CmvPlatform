from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final
from uuid import UUID

from messaging.json_value import JsonValue

ENVELOPE_VERSION: Final = 1


@dataclass(frozen=True)
class EventEnvelope:
    event_id: UUID
    event_type: str
    event_version: int
    producer: str
    tenant_id: UUID | None
    occurred_at: datetime
    origin_request_id: str
    traceparent: str | None
    payload: Mapping[str, JsonValue]

    def to_message(self) -> dict[str, JsonValue]:
        return {
            "version": ENVELOPE_VERSION,
            "eventId": str(self.event_id),
            "eventType": self.event_type,
            "eventVersion": self.event_version,
            "producer": self.producer,
            "tenantId": str(self.tenant_id) if self.tenant_id else None,
            "occurredAt": self.occurred_at.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "originRequestId": self.origin_request_id,
            "traceparent": self.traceparent,
            "payload": dict(self.payload),
        }
