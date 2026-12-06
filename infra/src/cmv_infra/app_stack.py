from aws_cdk import CfnOutput, Stack, Tags
from constructs import Construct

from cmv_infra.api_alarms import ApiAlarms
from cmv_infra.app_stack_inputs import AppStackInputs
from cmv_infra.bff_dependencies import BffDependencies
from cmv_infra.bff_function import BffFunction
from cmv_infra.http_api import HttpApi
from cmv_infra.module_table import ModuleTable
from cmv_infra.tenancy_modules import TenancyModules
from cmv_infra.web_distribution import WebDistribution


class AppStack(Stack):
    def __init__(self, scope: Construct, stack_id: str, inputs: AppStackInputs) -> None:
        super().__init__(scope, stack_id)
        settings = inputs.settings
        alarms = ApiAlarms(self, "Alarms", settings)
        modules = TenancyModules(self, "Tenancy", settings, inputs.tables, alarms.topic)
        bff = BffFunction(
            self,
            "AppBff",
            settings,
            BffDependencies(
                table=inputs.tables[ModuleTable.APP_BFF],
                identity=inputs.identity,
                organizations=modules.organizations,
                people=modules.people,
            ),
        )
        api = HttpApi(self, "HttpApi", settings, bff.function, inputs.identity)
        api.map_domain(settings, inputs.custom_domain)
        alarms.watch_server_errors(api.api)
        web = WebDistribution(self, "Web", settings, api.api, inputs.custom_domain)
        if inputs.custom_domain is not None:
            api.wait_for(web.distribution)
        CfnOutput(self, "DistributionDomain", value=web.distribution.distribution_domain_name)
        CfnOutput(self, "DistributionId", value=web.distribution.distribution_id)
        CfnOutput(self, "WebBucket", value=web.bucket.bucket_name)
        api_endpoint = f"https://{settings.api_host}" if inputs.custom_domain else api.api.api_endpoint
        CfnOutput(self, "ApiEndpoint", value=api_endpoint)
        Tags.of(self).add("Project", "CmvPlatform")
        Tags.of(self).add("Environment", settings.environment)
