from typing import Final

from aws_cdk import RemovalPolicy, Stack, Tags
from aws_cdk import aws_dynamodb as dynamodb
from constructs import Construct

from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.module_table import ModuleTable
from cmv_infra.resource_name import resource_name

PARTITION_KEY: Final = "pk"
SORT_KEY: Final = "sk"
EXPIRY_ATTRIBUTE: Final = "expiresAt"
STREAMED_TABLES: Final = frozenset({ModuleTable.ORGANIZATIONS})


class DataStack(Stack):
    def __init__(self, scope: Construct, stack_id: str, environment: DeploymentEnvironment) -> None:
        super().__init__(scope, stack_id)
        self.tables = {table: self._table(environment, table) for table in ModuleTable}
        Tags.of(self).add("Project", "CmvPlatform")
        Tags.of(self).add("Environment", environment)

    def _table(self, environment: DeploymentEnvironment, table: ModuleTable) -> dynamodb.TableV2:
        return dynamodb.TableV2(
            self,
            f"{table.name.title().replace('_', '')}Table",
            table_name=resource_name(environment, table),
            partition_key=dynamodb.Attribute(name=PARTITION_KEY, type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name=SORT_KEY, type=dynamodb.AttributeType.STRING),
            billing=dynamodb.Billing.on_demand(),
            time_to_live_attribute=EXPIRY_ATTRIBUTE,
            dynamo_stream=dynamodb.StreamViewType.NEW_IMAGE if table in STREAMED_TABLES else None,
            deletion_protection=True,
            removal_policy=RemovalPolicy.RETAIN,
        )
