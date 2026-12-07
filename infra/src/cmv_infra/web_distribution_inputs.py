from dataclasses import dataclass, field

from aws_cdk import aws_apigatewayv2 as apigateway

from cmv_infra.custom_domain import CustomDomain
from cmv_infra.environment_settings import EnvironmentSettings


@dataclass(frozen=True)
class WebDistributionInputs:
    settings: EnvironmentSettings
    api: apigateway.HttpApi
    custom_domain: CustomDomain | None
    edge_origin_proof: str = field(repr=False)
