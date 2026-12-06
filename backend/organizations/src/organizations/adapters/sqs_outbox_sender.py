from typing import TYPE_CHECKING, Final

from messaging.outbox_message import OutboxMessage

if TYPE_CHECKING:
    from mypy_boto3_sqs.client import SQSClient
    from mypy_boto3_sqs.type_defs import MessageAttributeValueTypeDef

STRING_DATA_TYPE: Final = "String"


def _attribute(value: str) -> MessageAttributeValueTypeDef:
    return {"DataType": STRING_DATA_TYPE, "StringValue": value}


class SqsOutboxSender:
    def __init__(self, client: SQSClient, queue_url: str) -> None:
        self._client = client
        self._queue_url = queue_url

    def send(self, message: OutboxMessage) -> None:
        self._client.send_message(
            QueueUrl=self._queue_url,
            MessageBody=message.body,
            MessageAttributes={name: _attribute(value) for name, value in message.attributes().items()},
        )
