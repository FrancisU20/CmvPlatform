from messaging.outbox_message import OutboxMessage
from messaging.outbox_relay import first_unsent


def _record(sequence: str, event_id: str) -> dict[str, dict[str, object]]:
    image = {
        "eventId": {"S": event_id},
        "message": {"S": "{}"},
        "originRequestId": {"S": "synthetic-request-1"},
    }
    return {"dynamodb": {"SequenceNumber": sequence, "NewImage": image}}


def test_first_unsent_stops_at_the_first_failure_so_the_stream_retries_in_order() -> None:
    sent: list[str] = []

    def send(message: OutboxMessage) -> None:
        if message.event_id == "event-2":
            raise ConnectionError
        sent.append(message.event_id)

    unsent = first_unsent([_record("1", "event-1"), _record("2", "event-2"), _record("3", "event-3")], send)

    assert unsent == "2"
    assert sent == ["event-1"]
