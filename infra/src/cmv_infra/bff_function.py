from pathlib import Path
from typing import Final

from aws_cdk import AssetHashType, BundlingOptions, DockerImage, Duration, RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from constructs import Construct

from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack
from cmv_infra.lambda_package import LambdaPackage
from cmv_infra.resource_name import resource_name
from cmv_infra.uv_local_bundling import UvLocalBundling

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[3]
LOG_RETENTION: Final = logs.RetentionDays.ONE_WEEK
MEMORY_MB: Final = 512
TIMEOUT_SECONDS: Final = 10
APP_BFF_PACKAGE: Final = LambdaPackage(
    project="cmv-app-bff",
    handler="app_bff.entrypoints.handler.lambda_handler",
    source_roots=(Path("backend/app_bff/src/app_bff"), Path("backend/observability/src/observability")),
)


class BffFunction(Construct):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        settings: EnvironmentSettings,
        table: dynamodb.ITableV2,
        identity: IdentityStack,
    ) -> None:
        super().__init__(scope, construct_id)
        name = resource_name(settings.environment, "app-bff")
        self.function = lambda_.Function(
            self,
            "Function",
            function_name=name,
            runtime=lambda_.Runtime.PYTHON_3_14,
            architecture=lambda_.Architecture.ARM_64,
            handler=APP_BFF_PACKAGE.handler,
            code=self._code(settings),
            memory_size=MEMORY_MB,
            timeout=Duration.seconds(TIMEOUT_SECONDS),
            tracing=lambda_.Tracing.ACTIVE,
            log_group=logs.LogGroup(
                self,
                "Logs",
                log_group_name=f"/aws/lambda/{name}",
                retention=LOG_RETENTION,
                removal_policy=RemovalPolicy.DESTROY,
            ),
            environment={
                "ENVIRONMENT": settings.environment,
                "TABLE_NAME": table.table_name,
                "USER_POOL_ID": identity.user_pool.user_pool_id,
                "WEB_CLIENT_ID": identity.web_client.user_pool_client_id,
                "MOBILE_CLIENT_ID": identity.mobile_client.user_pool_client_id,
                "COGNITO_DOMAIN": identity.domain.base_url().replace("https://", ""),
                "APP_ORIGIN": settings.app_origin,
                "SESSION_KEYS_PARAMETER": settings.session_keys_parameter,
                "POWERTOOLS_SERVICE_NAME": "app-bff",
            },
        )
        table.grant_read_write_data(self.function)
        self._grant_identity(settings, identity)

    def _code(self, settings: EnvironmentSettings) -> lambda_.Code:
        return lambda_.Code.from_asset(
            str(REPOSITORY_ROOT / "backend/app_bff"),
            asset_hash_type=AssetHashType.OUTPUT,
            bundling=BundlingOptions(
                image=DockerImage.from_registry("public.ecr.aws/sam/build-python3.14"),
                local=UvLocalBundling(APP_BFF_PACKAGE, settings.environment, REPOSITORY_ROOT),
            ),
        )

    def _grant_identity(self, settings: EnvironmentSettings, identity: IdentityStack) -> None:
        stack = Stack.of(self)
        self.function.add_to_role_policy(
            iam.PolicyStatement(
                actions=["cognito-idp:DescribeUserPoolClient", "cognito-idp:AdminUserGlobalSignOut"],
                resources=[identity.user_pool.user_pool_arn],
            )
        )
        self.function.add_to_role_policy(
            iam.PolicyStatement(
                actions=["ssm:GetParameter"],
                resources=[
                    stack.format_arn(
                        service="ssm", resource="parameter", resource_name=settings.session_keys_parameter.lstrip("/")
                    )
                ],
            )
        )
