from collections.abc import Iterator

import boto3
import pytest
from app_bff_doubles.bff_harness import BffHarness, build_harness
from app_bff_doubles.mutable_clock import MutableClock
from moto import mock_aws

TABLE_NAME = "cmv-test-app-bff"
START_TIME = 1_900_000_000


@pytest.fixture
def harness(monkeypatch: pytest.MonkeyPatch) -> Iterator[BffHarness]:
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "synthetic")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "synthetic")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    with mock_aws():
        dynamodb = boto3.client("dynamodb", region_name="us-east-1")
        dynamodb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[
                {"AttributeName": "pk", "AttributeType": "S"},
                {"AttributeName": "sk", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        yield build_harness(dynamodb, TABLE_NAME, MutableClock(START_TIME))
