from collections.abc import Iterator

import boto3
import pytest
from aws_lambda_powertools.utilities.typing import LambdaContext
from organizations.entrypoints import handler
from organizations_doubles.organizations_harness import TABLE_NAME, OrganizationsHarness

RELAY_QUEUE = "cmv-test-organizations-process"


@pytest.fixture
def relay_environment(organizations: OrganizationsHarness, monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    queue_url = boto3.client("sqs", region_name="us-east-1").create_queue(QueueName=RELAY_QUEUE)["QueueUrl"]
    monkeypatch.delenv("TABLE_NAME", raising=False)
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("PROCESS_QUEUE_URL", queue_url)
    handler._sender.cache_clear()
    yield queue_url
    handler._sender.cache_clear()


def test_relay_handler_sends_outbox_records_with_only_the_relay_environment(
    organizations: OrganizationsHarness, relay_environment: str
) -> None:
    organizations.start()
    outbox = organizations.dynamodb.scan(
        TableName=TABLE_NAME,
        FilterExpression="begins_with(pk, :prefix)",
        ExpressionAttributeValues={":prefix": {"S": "OUTBOX#"}},
    )["Items"]
    records: list[dict[str, dict[str, object]]] = [
        {"dynamodb": {"SequenceNumber": "1", "NewImage": image}} for image in outbox
    ]

    relayed = handler.relay_handler({"Records": records}, LambdaContext())
    received = boto3.client("sqs", region_name="us-east-1").receive_message(QueueUrl=relay_environment)["Messages"]

    assert relayed == {"batchItemFailures": []}
    assert [message["Body"] for message in received] == [image["message"]["S"] for image in outbox]
