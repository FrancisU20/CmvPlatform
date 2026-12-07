from collections.abc import Mapping
from dataclasses import dataclass

from aws_cdk import aws_dynamodb as dynamodb

from cmv_infra.custom_domain import CustomDomain
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack
from cmv_infra.module_table import ModuleTable


@dataclass(frozen=True)
class AppStackInputs:
    settings: EnvironmentSettings
    tables: Mapping[ModuleTable, dynamodb.ITableV2]
    identity: IdentityStack
    custom_domain: CustomDomain | None
