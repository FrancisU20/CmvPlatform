from collections.abc import Mapping
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.type_defs import AttributeValueTypeDef


PARTITION_KEY: Final = "pk"
SORT_KEY: Final = "sk"
EXPIRES_AT: Final = "expiresAt"
CONDITIONAL_CHECK_FAILED: Final = "ConditionalCheckFailedException"

type Item = Mapping[str, AttributeValueTypeDef]


def string(value: str) -> AttributeValueTypeDef:
    return {"S": value}


def number(value: int) -> AttributeValueTypeDef:
    return {"N": str(value)}


def binary(value: bytes) -> AttributeValueTypeDef:
    return {"B": value}


def item_key(partition: str, sort: str) -> dict[str, AttributeValueTypeDef]:
    return {PARTITION_KEY: string(partition), SORT_KEY: string(sort)}


def read_string(item: Item, name: str) -> str:
    return item[name]["S"]


def read_number(item: Item, name: str) -> int:
    return int(item[name]["N"])


def read_binary(item: Item, name: str) -> bytes:
    return bytes(item[name]["B"])
