from dataclasses import dataclass

from aws_cdk import aws_dynamodb as dynamodb

from cmv_infra.custom_domain import CustomDomain
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack


@dataclass(frozen=True)
class AppStackInputs:
    settings: EnvironmentSettings
    table: dynamodb.ITableV2
    identity: IdentityStack
    custom_domain: CustomDomain | None
