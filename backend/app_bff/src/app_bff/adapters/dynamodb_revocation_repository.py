from typing import TYPE_CHECKING, Final

from botocore.exceptions import ClientError

from app_bff.adapters.dynamodb_item import CONDITIONAL_CHECK_FAILED, EXPIRES_AT, item_key, number, read_number

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.client import DynamoDBClient


ACCOUNT_PREFIX: Final = "ACCOUNT#"
REVOCATION_SORT: Final = "REVOCATION"
REVOKED_BEFORE: Final = "revokedBefore"


def _key(account_id: str) -> dict[str, dict[str, str]]:
    return {"pk": {"S": f"{ACCOUNT_PREFIX}{account_id}"}, "sk": {"S": REVOCATION_SORT}}


class DynamoDbRevocationRepository:
    def __init__(self, client: DynamoDBClient, table_name: str) -> None:
        self._client = client
        self._table = table_name

    def revoked_before(self, account_id: str) -> int | None:
        found = self._client.get_item(TableName=self._table, Key=_key(account_id), ConsistentRead=True)
        item = found.get("Item")
        return read_number(item, REVOKED_BEFORE) if item else None

    def raise_revoked_before(self, account_id: str, revoked_before: int, expires_at: int) -> None:
        try:
            self._client.update_item(
                TableName=self._table,
                Key=_key(account_id),
                UpdateExpression="SET revokedBefore = :revoked_before, expiresAt = :expires_at",
                ConditionExpression="attribute_not_exists(revokedBefore) OR revokedBefore < :revoked_before",
                ExpressionAttributeValues={
                    ":revoked_before": number(revoked_before),
                    ":expires_at": number(expires_at),
                },
            )
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") != CONDITIONAL_CHECK_FAILED:
                raise

    def family_revoked(self, family: str, now: int) -> bool:
        found = self._client.get_item(
            TableName=self._table, Key=item_key(f"MOBILE#{family}", REVOCATION_SORT), ConsistentRead=True
        )
        item = found.get("Item")
        return bool(item and read_number(item, EXPIRES_AT) > now)

    def revoke_family(self, family: str, expires_at: int) -> None:
        self._client.put_item(
            TableName=self._table,
            Item={**item_key(f"MOBILE#{family}", REVOCATION_SORT), EXPIRES_AT: number(expires_at)},
        )
