from collections.abc import Iterator

import boto3
import pytest
from moto import mock_aws
from organizations_doubles.organizations_harness import TABLE_NAME, OrganizationsHarness, build_organizations_harness


@pytest.fixture
def organizations(monkeypatch: pytest.MonkeyPatch) -> Iterator[OrganizationsHarness]:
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
        yield build_organizations_harness(dynamodb)
