import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from jsonschema import Draft202012Validator, FormatChecker
from messaging.event_envelope import EventEnvelope

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "contracts" / "event-envelope.v1.schema.json"


def test_to_message_event_matches_envelope_contract() -> None:
    envelope = EventEnvelope(
        event_id=UUID("6f1b8d0e-0000-4000-8000-000000000061"),
        event_type="HouseholdMemberJoined",
        event_version=1,
        producer="households",
        tenant_id=UUID("6f1b8d0e-0000-4000-8000-000000000001"),
        occurred_at=datetime(2026, 11, 30, 12, 0, tzinfo=UTC),
        origin_request_id="synthetic-request-1",
        traceparent=None,
        payload={"role": "Manager"},
    )
    validator = Draft202012Validator(json.loads(SCHEMA_PATH.read_text()), format_checker=FormatChecker())

    assert list(validator.iter_errors(envelope.to_message())) == []
