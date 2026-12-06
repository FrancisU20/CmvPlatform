from collections.abc import Mapping
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.type_defs import AttributeValueTypeDef

PARTITION_KEY: Final = "pk"
SORT_KEY: Final = "sk"
EXPIRES_AT: Final = "expiresAt"
TRANSACTION_CANCELED: Final = "TransactionCanceledException"
CONDITION_FAILED_REASON: Final = "ConditionalCheckFailed"

type Item = Mapping[str, AttributeValueTypeDef]


def string(value: str) -> AttributeValueTypeDef:
    return {"S": value}


def number(value: int) -> AttributeValueTypeDef:
    return {"N": str(value)}


def item_key(partition: str, sort: str) -> dict[str, AttributeValueTypeDef]:
    return {PARTITION_KEY: string(partition), SORT_KEY: string(sort)}


def read_string(item: Item, name: str) -> str:
    return item[name]["S"]


def read_optional(item: Item, name: str) -> str | None:
    return item[name]["S"] if name in item else None


def tenant_partition(tenant_id: str) -> str:
    return f"TENANT#{tenant_id}"
