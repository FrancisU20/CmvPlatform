from typing import TYPE_CHECKING, Final

from botocore.exceptions import ClientError

from app_bff.adapters.dynamodb_item import (
    CONDITIONAL_CHECK_FAILED,
    EXPIRES_AT,
    Item,
    binary,
    item_key,
    number,
    read_binary,
    read_number,
    read_string,
    string,
)
from app_bff.domain.sealed_value import SealedValue
from app_bff.domain.web_session import WebSession

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.client import DynamoDBClient
    from mypy_boto3_dynamodb.type_defs import AttributeValueTypeDef


SESSION_PREFIX: Final = "SESSION#"
SESSION_SORT: Final = "SESSION"


def _session(session_hash: str, item: Item) -> WebSession:
    return WebSession(
        session_hash=session_hash,
        account_id=read_string(item, "accountId"),
        sealed_tokens=SealedValue(
            read_string(item, "keyId"), read_binary(item, "nonce"), read_binary(item, "ciphertext")
        ),
        created_at=read_number(item, "createdAt"),
        expires_at=read_number(item, EXPIRES_AT),
        access_expires_at=read_number(item, "accessExpiresAt"),
        version=read_number(item, "version"),
    )


class DynamoDbSessionRepository:
    def __init__(self, client: DynamoDBClient, table_name: str, prefix: str = SESSION_PREFIX) -> None:
        self._client = client
        self._table = table_name
        self._prefix = prefix

    def _key(self, session_hash: str) -> dict[str, AttributeValueTypeDef]:
        return item_key(f"{self._prefix}{session_hash}", SESSION_SORT)

    def find(self, session_hash: str) -> WebSession | None:
        found = self._client.get_item(TableName=self._table, Key=self._key(session_hash), ConsistentRead=True)
        item = found.get("Item")
        return _session(session_hash, item) if item else None

    def create(self, session: WebSession) -> None:
        self._client.put_item(
            TableName=self._table,
            Item={
                **self._key(session.session_hash),
                "accountId": string(session.account_id),
                "keyId": string(session.sealed_tokens.key_id),
                "nonce": binary(session.sealed_tokens.nonce),
                "ciphertext": binary(session.sealed_tokens.ciphertext),
                "createdAt": number(session.created_at),
                EXPIRES_AT: number(session.expires_at),
                "accessExpiresAt": number(session.access_expires_at),
                "version": number(session.version),
            },
            ConditionExpression="attribute_not_exists(pk)",
        )

    def delete(self, session_hash: str) -> None:
        self._client.delete_item(TableName=self._table, Key=self._key(session_hash))

    def acquire_refresh_lease(self, session: WebSession, lease_until: int, now: int) -> bool:
        return self._conditional_update(
            session.session_hash,
            update="SET refreshLeaseUntil = :lease",
            condition="version = :version AND (attribute_not_exists(refreshLeaseUntil) OR refreshLeaseUntil < :now)",
            values={":lease": number(lease_until), ":version": number(session.version), ":now": number(now)},
        )

    def save_refreshed(self, session: WebSession, lease_until: int) -> bool:
        return self._conditional_update(
            session.session_hash,
            update=(
                "SET keyId = :key_id, nonce = :nonce, ciphertext = :ciphertext, "
                "accessExpiresAt = :access_expires_at, version = :version REMOVE refreshLeaseUntil"
            ),
            condition="version = :previous AND refreshLeaseUntil = :lease",
            values={
                ":key_id": string(session.sealed_tokens.key_id),
                ":nonce": binary(session.sealed_tokens.nonce),
                ":ciphertext": binary(session.sealed_tokens.ciphertext),
                ":access_expires_at": number(session.access_expires_at),
                ":version": number(session.version),
                ":previous": number(session.version - 1),
                ":lease": number(lease_until),
            },
        )

    def _conditional_update(self, session_hash: str, update: str, condition: str, values: Item) -> bool:
        try:
            self._client.update_item(
                TableName=self._table,
                Key=self._key(session_hash),
                UpdateExpression=update,
                ConditionExpression=condition,
                ExpressionAttributeValues=values,
            )
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") == CONDITIONAL_CHECK_FAILED:
                return False
            raise
        return True
