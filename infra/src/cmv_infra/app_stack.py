from aws_cdk import CfnOutput, Stack, Tags
from aws_cdk import aws_dynamodb as dynamodb
from constructs import Construct

from cmv_infra.bff_function import BffFunction
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.http_api import HttpApi
from cmv_infra.identity_stack import IdentityStack
from cmv_infra.web_distribution import WebDistribution


class AppStack(Stack):
    def __init__(
        self,
        scope: Construct,
        stack_id: str,
        settings: EnvironmentSettings,
        table: dynamodb.ITableV2,
        identity: IdentityStack,
    ) -> None:
        super().__init__(scope, stack_id)
        bff = BffFunction(self, "AppBff", settings, table, identity)
        api = HttpApi(self, "HttpApi", settings, bff.function, identity)
        web = WebDistribution(self, "Web", settings, api.api)
        CfnOutput(self, "DistributionDomain", value=web.distribution.distribution_domain_name)
        CfnOutput(self, "ApiEndpoint", value=api.api.api_endpoint)
        Tags.of(self).add("Project", "CmvPlatform")
        Tags.of(self).add("Environment", settings.environment)
