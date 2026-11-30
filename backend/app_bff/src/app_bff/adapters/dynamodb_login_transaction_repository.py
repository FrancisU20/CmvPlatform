from typing import TYPE_CHECKING, Final

from botocore.exceptions import ClientError

from app_bff.adapters.dynamodb_item import (
    CONDITIONAL_CHECK_FAILED,
    EXPIRES_AT,
    binary,
    item_key,
    number,
    read_binary,
    read_number,
    read_string,
    string,
)
from app_bff.domain.login_transaction import LoginTransaction
from app_bff.domain.sealed_value import SealedValue

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.client import DynamoDBClient


LOGIN_PREFIX: Final = "LOGIN#"
LOGIN_SORT: Final = "LOGIN"


class DynamoDbLoginTransactionRepository:
    def __init__(self, client: DynamoDBClient, table_name: str) -> None:
        self._client = client
        self._table = table_name

    def save(self, transaction: LoginTransaction) -> None:
        self._client.put_item(
            TableName=self._table,
            Item={
                **item_key(f"{LOGIN_PREFIX}{transaction.state_hash}", LOGIN_SORT),
                "binderHash": string(transaction.binder_hash),
                "keyId": string(transaction.sealed_secrets.key_id),
                "nonce": binary(transaction.sealed_secrets.nonce),
                "ciphertext": binary(transaction.sealed_secrets.ciphertext),
                EXPIRES_AT: number(transaction.expires_at),
            },
            ConditionExpression="attribute_not_exists(pk)",
        )

    def take(self, state_hash: str) -> LoginTransaction | None:
        try:
            removed = self._client.delete_item(
                TableName=self._table,
                Key=item_key(f"{LOGIN_PREFIX}{state_hash}", LOGIN_SORT),
                ConditionExpression="attribute_exists(pk)",
                ReturnValues="ALL_OLD",
            )
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") == CONDITIONAL_CHECK_FAILED:
                return None
            raise
        item = removed["Attributes"]
        return LoginTransaction(
            state_hash=state_hash,
            binder_hash=read_string(item, "binderHash"),
            sealed_secrets=SealedValue(
                read_string(item, "keyId"), read_binary(item, "nonce"), read_binary(item, "ciphertext")
            ),
            expires_at=read_number(item, EXPIRES_AT),
        )
