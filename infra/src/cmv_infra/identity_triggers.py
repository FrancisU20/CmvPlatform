from dataclasses import replace
from pathlib import Path
from typing import Final

from aws_cdk import Stack
from aws_cdk import aws_cognito as cognito
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from constructs import Construct

from cmv_infra.bff_package import APP_BFF_PACKAGE
from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.module_function import module_function
from cmv_infra.module_function_spec import ModuleFunctionSpec
from cmv_infra.resource_name import resource_name

WEB_CLIENT_COMPONENT: Final = "member-web"
MOBILE_CLIENT_COMPONENT: Final = "member-mobile"


def _trigger(scope: Construct, settings: EnvironmentSettings, component: str, handler: str) -> lambda_.Function:
    function = module_function(
        scope,
        settings,
        ModuleFunctionSpec(
            component=component,
            package=replace(APP_BFF_PACKAGE, handler=f"app_bff.entrypoints.{handler}.lambda_handler"),
            asset_root=Path("backend/app_bff"),
            timeout_seconds=4,
            environment={
                "DIRECT_WEB_CLIENT_NAME": resource_name(settings.environment, WEB_CLIENT_COMPONENT),
                "DIRECT_MOBILE_CLIENT_NAME": resource_name(settings.environment, MOBILE_CLIENT_COMPONENT),
            },
        ),
    )
    function.add_to_role_policy(
        iam.PolicyStatement(
            actions=["cognito-idp:DescribeUserPoolClient"],
            resources=[Stack.of(scope).format_arn(service="cognito-idp", resource="userpool", resource_name="*")],
        )
    )
    return function


def add_identity_triggers(scope: Construct, settings: EnvironmentSettings, pool: cognito.UserPool) -> None:
    scope_trigger = _trigger(scope, settings, "identity-mobile-scope", "mobile_scope_trigger")
    pool.add_trigger(cognito.UserPoolOperation.PRE_TOKEN_GENERATION_CONFIG, scope_trigger, cognito.LambdaVersion.V2_0)
    if settings.environment == DeploymentEnvironment.DEV:
        signup_scope = Construct(scope, "DevSignup")
        signup = _trigger(signup_scope, settings, "identity-dev-signup", "dev_signup_trigger")
        pool.add_trigger(cognito.UserPoolOperation.PRE_SIGN_UP, signup)
