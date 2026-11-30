from dataclasses import dataclass

from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_dynamodb as dynamodb

from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack


@dataclass(frozen=True)
class AppStackInputs:
    settings: EnvironmentSettings
    table: dynamodb.ITableV2
    identity: IdentityStack
    app_certificate: acm.ICertificate | None
    api_certificate: acm.ICertificate | None
