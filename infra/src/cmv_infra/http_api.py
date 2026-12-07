import json
from typing import Final

from aws_cdk import RemovalPolicy
from aws_cdk import aws_apigatewayv2 as apigateway
from aws_cdk import aws_apigatewayv2_authorizers as authorizers
from aws_cdk import aws_apigatewayv2_integrations as integrations
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_route53 as route53
from aws_cdk import aws_route53_targets as targets
from constructs import Construct

from cmv_infra.custom_domain import CustomDomain
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack
from cmv_infra.resource_name import resource_name

THROTTLE_RATE: Final = 50
THROTTLE_BURST: Final = 100
ACCESS_LOG_FORMAT: Final = json.dumps(
    {
        "requestId": "$context.requestId",
        "routeKey": "$context.routeKey",
        "status": "$context.status",
        "responseLatency": "$context.responseLatency",
        "integrationStatus": "$context.integrationStatus",
        "integrationLatency": "$context.integrationLatency",
        "errorMessage": "$context.error.message",
        "authorizerError": "$context.authorizer.error",
    }
)
WEB_PREFIX: Final = "/web/{proxy+}"
MOBILE_AUTH_ACTIONS: Final = (
    "register",
    "confirm",
    "resend",
    "login",
    "forgot-password",
    "reset-password",
    "refresh",
    "logout",
)
MOBILE_API_SCOPE: Final = "cmv-api/mobile"
MOBILE_PREFIX: Final = "/m/{proxy+}"


class HttpApi(Construct):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        settings: EnvironmentSettings,
        function: lambda_.IFunction,
        identity: IdentityStack,
    ) -> None:
        super().__init__(scope, construct_id)
        integration = integrations.HttpLambdaIntegration("AppBff", function)
        self.api = apigateway.HttpApi(self, "Api", api_name=resource_name(settings.environment, "api"))
        self.api.add_routes(path=WEB_PREFIX, methods=[apigateway.HttpMethod.ANY], integration=integration)
        tuple(
            self.api.add_routes(path=f"/m/auth/{action}", methods=[apigateway.HttpMethod.POST], integration=integration)
            for action in MOBILE_AUTH_ACTIONS
        )
        self.api.add_routes(
            path=MOBILE_PREFIX,
            methods=[apigateway.HttpMethod.ANY],
            integration=integration,
            authorization_scopes=[MOBILE_API_SCOPE],
            authorizer=authorizers.HttpJwtAuthorizer(
                "MobileJwt",
                f"https://cognito-idp.{identity.region}.amazonaws.com/{identity.user_pool.user_pool_id}",
                jwt_audience=[identity.mobile_client.user_pool_client_id],
            ),
        )
        self._configure_stage(settings)

    def _configure_stage(self, settings: EnvironmentSettings) -> None:
        access_logs = logs.LogGroup(
            self,
            "AccessLogs",
            log_group_name=f"/aws/apigateway/{resource_name(settings.environment, 'api')}",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        stage = self.api.default_stage
        if stage is None:
            raise ValueError("the HTTP API must have a default stage")
        cfn_stage = stage.node.default_child
        if not isinstance(cfn_stage, apigateway.CfnStage):
            raise TypeError("the default stage must be a CfnStage")
        cfn_stage.access_log_settings = apigateway.CfnStage.AccessLogSettingsProperty(
            destination_arn=access_logs.log_group_arn, format=ACCESS_LOG_FORMAT
        )
        cfn_stage.default_route_settings = apigateway.CfnStage.RouteSettingsProperty(
            throttling_rate_limit=THROTTLE_RATE, throttling_burst_limit=THROTTLE_BURST
        )

    def wait_for(self, dependency: Construct) -> None:
        cfn_api = self.api.node.default_child
        if cfn_api is None:
            raise ValueError("the HTTP API must have a CloudFormation resource")
        cfn_api.node.add_dependency(dependency)

    def map_domain(self, settings: EnvironmentSettings, custom_domain: CustomDomain | None) -> None:
        if custom_domain is None:
            return
        cfn_api = self.api.node.default_child
        if not isinstance(cfn_api, apigateway.CfnApi):
            raise TypeError("the HTTP API must be a CfnApi")
        cfn_api.disable_execute_api_endpoint = True
        domain = apigateway.DomainName(
            self, "MobileDomain", domain_name=settings.api_host, certificate=custom_domain.api_certificate
        )
        apigateway.ApiMapping(self, "MobileMapping", api=self.api, domain_name=domain)
        route53.ARecord(
            self,
            "MobileAlias",
            zone=custom_domain.zone,
            record_name=settings.api_host,
            target=route53.RecordTarget.from_alias(
                targets.ApiGatewayv2DomainProperties(domain.regional_domain_name, domain.regional_hosted_zone_id)
            ),
        )
