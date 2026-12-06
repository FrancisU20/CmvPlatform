from typing import TYPE_CHECKING, Final

from organizations.adapters.dynamodb_item import Item, item_key, read_optional, read_string, string, tenant_partition
from organizations.domain.grant import Grant
from organizations.domain.grant_scope_kind import GrantScopeKind
from organizations.domain.membership import Membership
from organizations.domain.membership_status import MembershipStatus

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.client import DynamoDBClient
    from mypy_boto3_dynamodb.type_defs import AttributeValueTypeDef

MEMBERSHIP_PREFIX: Final = "MEMBERSHIP#"
GRANT_PREFIX: Final = "GRANT#"


def membership_key(tenant_id: str, person_id: str) -> dict[str, AttributeValueTypeDef]:
    return item_key(tenant_partition(tenant_id), f"{MEMBERSHIP_PREFIX}{person_id}")


def _grant(item: Item) -> Grant:
    return Grant(
        kind=GrantScopeKind(read_string(item, "scopeKind")),
        site_id=read_optional(item, "siteId"),
        resource_type=read_optional(item, "resourceType"),
        resource_id=read_optional(item, "resourceId"),
        actions=frozenset(item["actions"]["SS"]),
    )


class DynamoDbMembershipDirectory:
    def __init__(self, client: DynamoDBClient, table_name: str) -> None:
        self._client = client
        self._table = table_name

    def find(self, tenant_id: str, person_id: str) -> Membership | None:
        item = self._client.get_item(
            TableName=self._table, Key=membership_key(tenant_id, person_id), ConsistentRead=True
        ).get("Item")
        if item is None:
            return None
        return Membership(
            tenant_id=tenant_id,
            person_id=person_id,
            account_id=read_string(item, "accountId"),
            status=MembershipStatus(read_string(item, "membershipStatus")),
            primary_site_id=read_optional(item, "primarySiteId"),
        )

    def grants(self, tenant_id: str, person_id: str) -> tuple[Grant, ...]:
        found = self._client.query(
            TableName=self._table,
            KeyConditionExpression="pk = :partition AND begins_with(sk, :prefix)",
            ExpressionAttributeValues={
                ":partition": string(tenant_partition(tenant_id)),
                ":prefix": string(f"{GRANT_PREFIX}{person_id}#"),
            },
            ConsistentRead=True,
        )
        return tuple(_grant(item) for item in found.get("Items", []))
