from pathlib import Path
from typing import Final

from aws_cdk import Stack
from aws_cdk import aws_iam as iam
from constructs import Construct

from cmv_infra.bff_dependencies import BffDependencies
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack
from cmv_infra.lambda_package import LambdaPackage
from cmv_infra.module_function import module_function
from cmv_infra.module_function_spec import ModuleFunctionSpec

APP_BFF_PACKAGE: Final = LambdaPackage(
    project="cmv-app-bff",
    handler="app_bff.entrypoints.handler.lambda_handler",
    source_roots=(
        Path("backend/app_bff/src/app_bff"),
        Path("backend/observability/src/observability"),
        Path("backend/messaging/src/messaging"),
    ),
)


class BffFunction(Construct):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        settings: EnvironmentSettings,
        dependencies: BffDependencies,
    ) -> None:
        super().__init__(scope, construct_id)
        table = dependencies.table
        identity = dependencies.identity
        self.function = module_function(
            self,
            settings,
            ModuleFunctionSpec(
                component="app-bff",
                package=APP_BFF_PACKAGE,
                asset_root=Path("backend/app_bff"),
                environment={
                    "TABLE_NAME": table.table_name,
                    "USER_POOL_ID": identity.user_pool.user_pool_id,
                    "WEB_CLIENT_ID": identity.web_client.user_pool_client_id,
                    "MOBILE_CLIENT_ID": identity.mobile_client.user_pool_client_id,
                    "COGNITO_DOMAIN": identity.domain.base_url().replace("https://", ""),
                    "APP_ORIGIN": settings.app_origin,
                    "SESSION_KEYS_PARAMETER": settings.session_keys_parameter,
                    "ORGANIZATIONS_FUNCTION": dependencies.organizations.function_name,
                    "PEOPLE_FUNCTION": dependencies.people.function_name,
                },
            ),
        )
        table.grant_read_write_data(self.function)
        dependencies.organizations.grant_invoke(self.function)
        dependencies.people.grant_invoke(self.function)
        self._grant_identity(settings, identity)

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
