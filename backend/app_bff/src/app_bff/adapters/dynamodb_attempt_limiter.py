from typing import TYPE_CHECKING, Final

from botocore.exceptions import ClientError

from app_bff.adapters.dynamodb_item import CONDITIONAL_CHECK_FAILED, EXPIRES_AT, item_key, number
from app_bff.domain.attempt_policy import ATTEMPT_WINDOW_SECONDS, ATTEMPTS_PER_WINDOW

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.client import DynamoDBClient

ATTEMPT_PREFIX: Final = "ATTEMPTS#"


class DynamoDbAttemptLimiter:
    def __init__(self, client: DynamoDBClient, table_name: str) -> None:
        self._client = client
        self._table = table_name

    def retry_after(self, account_id: str, bucket: str, now: int) -> int | None:
        window_start = now - now % ATTEMPT_WINDOW_SECONDS
        window_end = window_start + ATTEMPT_WINDOW_SECONDS
        try:
            self._client.update_item(
                TableName=self._table,
                Key=item_key(f"{ATTEMPT_PREFIX}{account_id}", f"{bucket}#{window_start}"),
                UpdateExpression=f"ADD attempts :one SET {EXPIRES_AT} = :expires",
                ConditionExpression="attribute_not_exists(attempts) OR attempts < :limit",
                ExpressionAttributeValues={
                    ":one": number(1),
                    ":limit": number(ATTEMPTS_PER_WINDOW),
                    ":expires": number(window_end),
                },
            )
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") == CONDITIONAL_CHECK_FAILED:
                return max(window_end - now, 1)
            raise
        return None
