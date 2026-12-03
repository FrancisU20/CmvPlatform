import json

from aws_cdk import App
from aws_cdk.assertions import Match, Template
from cmv_infra.app_stack import AppStack
from cmv_infra.app_stack_inputs import AppStackInputs
from cmv_infra.data_stack import DataStack
from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack
from cmv_infra.module_table import ModuleTable


def _stacks() -> tuple[Template, Template]:
    app = App(context={"aws:cdk:bundling-stacks": []})
    settings = EnvironmentSettings.from_context(app, DeploymentEnvironment.DEV)
    data = DataStack(app, "cmv-dev-data", DeploymentEnvironment.DEV)
    identity = IdentityStack(app, "cmv-dev-identity", settings)
    stack = AppStack(
        app, "cmv-dev-app", AppStackInputs(settings, data.tables[ModuleTable.APP_BFF], identity, None, None)
    )
    return Template.from_stack(identity), Template.from_stack(stack)


def test_identity_stack_dev_separates_confidential_web_client_from_public_mobile_client() -> None:
    identity, _ = _stacks()

    clients = {
        client["Properties"]["GenerateSecret"]: client["Properties"]
        for client in identity.find_resources("AWS::Cognito::UserPoolClient").values()
    }

    identity.has_resource_properties(
        "AWS::Cognito::UserPool", {"UserPoolTier": "ESSENTIALS", "MfaConfiguration": "OFF"}
    )
    assert clients[True]["CallbackURLs"] == ["https://cmv-dev-app.cmvplatform.example/auth/callback"]
    assert clients[False]["CallbackURLs"] == ["cmvplatform://auth/callback"]
    assert all("aws.cognito.signin.user.admin" not in client["AllowedOAuthScopes"] for client in clients.values())
    assert all(client["EnableTokenRevocation"] for client in clients.values())


def test_app_stack_dev_protects_mobile_routes_and_keeps_access_logs_free_of_integration_errors() -> None:
    _, app = _stacks()

    stage = next(iter(app.find_resources("AWS::ApiGatewayV2::Stage").values()))["Properties"]
    routes = {
        route["Properties"]["RouteKey"]: route["Properties"]
        for route in app.find_resources("AWS::ApiGatewayV2::Route").values()
    }

    assert "integrationErrorMessage" not in stage["AccessLogSettings"]["Format"]
    assert json.loads(stage["AccessLogSettings"]["Format"])["requestId"] == "$context.requestId"
    assert routes["ANY /m/{proxy+}"]["AuthorizationType"] == "JWT"
    assert routes["ANY /auth/{proxy+}"].get("AuthorizationType", "NONE") == "NONE"
    app.has_resource_properties(
        "AWS::Lambda::Function", {"Runtime": "python3.14", "Architectures": ["arm64"], "Environment": Match.any_value()}
    )
    app.has_resource_properties(
        "AWS::CloudFront::Distribution",
        {
            "DistributionConfig": Match.object_like(
                {"CacheBehaviors": Match.array_with([Match.object_like({"PathPattern": "/web/*"})])}
            )
        },
    )
