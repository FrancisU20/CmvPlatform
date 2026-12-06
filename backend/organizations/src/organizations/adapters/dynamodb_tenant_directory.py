from typing import TYPE_CHECKING, Final

from organizations.adapters.dynamodb_item import Item, item_key, read_string, string, tenant_partition
from organizations.domain.enrollment_policy import EnrollmentPolicy
from organizations.domain.site import Site
from organizations.domain.site_status import SiteStatus
from organizations.domain.tenant import Tenant
from organizations.domain.tenant_lifecycle import TenantLifecycle

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.client import DynamoDBClient
    from mypy_boto3_dynamodb.type_defs import AttributeValueTypeDef, TransactWriteItemTypeDef

TENANT_SORT: Final = "TENANT"
SITE_PREFIX: Final = "SITE#"


def tenant_key(tenant_id: str) -> dict[str, AttributeValueTypeDef]:
    return item_key(tenant_partition(tenant_id), TENANT_SORT)


def site_key(tenant_id: str, site_id: str) -> dict[str, AttributeValueTypeDef]:
    return item_key(tenant_partition(tenant_id), f"{SITE_PREFIX}{site_id}")


def _site(tenant_id: str, item: Item) -> Site:
    return Site(
        site_id=read_string(item, "siteId"),
        tenant_id=tenant_id,
        display_name=read_string(item, "displayName"),
        status=SiteStatus(read_string(item, "siteStatus")),
    )


class DynamoDbTenantDirectory:
    def __init__(self, client: DynamoDBClient, table_name: str) -> None:
        self._client = client
        self._table = table_name

    def find_tenant(self, tenant_id: str) -> Tenant | None:
        item = self._client.get_item(TableName=self._table, Key=tenant_key(tenant_id), ConsistentRead=True).get("Item")
        if item is None:
            return None
        return Tenant(
            tenant_id=tenant_id,
            display_name=read_string(item, "displayName"),
            lifecycle=TenantLifecycle(read_string(item, "lifecycle")),
            enrollment_policy=EnrollmentPolicy(read_string(item, "enrollmentPolicy")),
        )

    def sites(self, tenant_id: str) -> tuple[Site, ...]:
        found = self._client.query(
            TableName=self._table,
            KeyConditionExpression="pk = :partition AND begins_with(sk, :prefix)",
            ExpressionAttributeValues={
                ":partition": string(tenant_partition(tenant_id)),
                ":prefix": string(SITE_PREFIX),
            },
            ConsistentRead=True,
        )
        return tuple(_site(tenant_id, item) for item in found.get("Items", []))

    def find_site(self, tenant_id: str, site_id: str) -> Site | None:
        item = self._client.get_item(TableName=self._table, Key=site_key(tenant_id, site_id), ConsistentRead=True).get(
            "Item"
        )
        return None if item is None else _site(tenant_id, item)

    def save(self, tenant: Tenant, sites: tuple[Site, ...]) -> None:
        tenant_item: TransactWriteItemTypeDef = {
            "Put": {
                "TableName": self._table,
                "Item": {
                    **tenant_key(tenant.tenant_id),
                    "displayName": string(tenant.display_name),
                    "lifecycle": string(tenant.lifecycle.value),
                    "enrollmentPolicy": string(tenant.enrollment_policy.value),
                },
            }
        }
        site_items: list[TransactWriteItemTypeDef] = [
            {
                "Put": {
                    "TableName": self._table,
                    "Item": {
                        **site_key(site.tenant_id, site.site_id),
                        "siteId": string(site.site_id),
                        "displayName": string(site.display_name),
                        "siteStatus": string(site.status.value),
                    },
                }
            }
            for site in sites
        ]
        self._client.transact_write_items(TransactItems=[tenant_item, *site_items])
