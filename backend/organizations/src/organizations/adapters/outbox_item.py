import json
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

from messaging.event_envelope import EventEnvelope
from messaging.json_value import JsonValue

from organizations.adapters.dynamodb_item import EXPIRES_AT, item_key, number, string
from organizations.application.process_trace import ProcessTrace

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.type_defs import TransactWriteItemTypeDef

PRODUCER: Final = "organizations"
OUTBOX_PREFIX: Final = "OUTBOX#"
OUTBOX_SORT: Final = "OUTBOX"
OUTBOX_RETENTION_SECONDS: Final = 7 * 24 * 60 * 60
EVENT_NAMESPACE: Final = uuid.UUID("5f0c7a1e-2b3d-5c4e-8f6a-7b8c9d0e1f2a")


def outbox_put(table: str, event: EventEnvelope, now: int) -> TransactWriteItemTypeDef:
    trace = {"traceparent": string(event.traceparent)} if event.traceparent else {}
    return {
        "Put": {
            "TableName": table,
            "Item": {
                **item_key(f"{OUTBOX_PREFIX}{event.event_id}", OUTBOX_SORT),
                "eventId": string(str(event.event_id)),
                "message": string(json.dumps(event.to_message(), separators=(",", ":"), ensure_ascii=False)),
                "originRequestId": string(event.origin_request_id),
                **trace,
                EXPIRES_AT: number(now + OUTBOX_RETENTION_SECONDS),
            },
            "ConditionExpression": "attribute_not_exists(pk)",
        }
    }


def domain_event(
    event_type: str, tenant_id: str, payload: dict[str, JsonValue], trace: ProcessTrace, now: int
) -> EventEnvelope:
    identity = f"{event_type}:{json.dumps(payload, sort_keys=True)}"
    return EventEnvelope(
        event_id=uuid.uuid5(EVENT_NAMESPACE, identity),
        event_type=event_type,
        event_version=1,
        producer=PRODUCER,
        tenant_id=uuid.UUID(tenant_id),
        occurred_at=datetime.fromtimestamp(now, UTC),
        origin_request_id=trace.request_id,
        traceparent=trace.traceparent,
        payload=payload,
    )
