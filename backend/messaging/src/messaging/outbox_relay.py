from collections.abc import Callable, Mapping, Sequence
from typing import Final

from messaging.outbox_message import OutboxMessage, StreamImage

STREAM_FIELD: Final = "dynamodb"

type StreamRecord = Mapping[str, Mapping[str, object]]
type MessageSender = Callable[[OutboxMessage], None]


def _image(record: StreamRecord) -> StreamImage:
    image = record.get(STREAM_FIELD, {}).get("NewImage")
    return image if isinstance(image, dict) else {}


def _sequence_number(record: StreamRecord) -> str:
    return str(record.get(STREAM_FIELD, {}).get("SequenceNumber", ""))


def first_unsent(records: Sequence[StreamRecord], send: MessageSender) -> str | None:
    if not records:
        return None
    first, *remaining = records
    try:
        send(OutboxMessage.read(_image(first)))
    except Exception:
        return _sequence_number(first)
    return first_unsent(remaining, send)
