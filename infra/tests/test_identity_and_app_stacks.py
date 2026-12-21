import json

import pytest
from aws_cdk import App
from aws_cdk.assertions import Match, Template
from cmv_infra.app import apply_boundary
from cmv_infra.app_stack import AppStack
from cmv_infra.app_stack_inputs import AppStackInputs
from cmv_infra.certificate_stack import CertificateStack
from cmv_infra.data_stack import DataStack
from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_stack import IdentityStack

SYNTHETIC_ZONE = "Z0000000000000EXAMPLE"


def _stacks(
    *,
    environment: DeploymentEnvironment = DeploymentEnvironment.DEV,
    custom_domain: bool = False,
    alarm_email: str = "",
    prepare_cutover: bool = False,
    pause_cutover: bool = False,
) -> tuple[Template, Template]:
    context: dict[str, object] = {
        "aws:cdk:bundling-stacks": [],
        "alarmEmail": alarm_email,
        "prepareIdentityCutover": prepare_cutover,
        "pauseIdentityCutover": pause_cutover,
    }
    domain = {"hostedZoneId": SYNTHETIC_ZONE, "parentDomain": "cmvplatform.example"}
    app = App(context=context | domain if custom_domain else context)
    settings = EnvironmentSettings.from_context(app, environment)
    certificates = CertificateStack(app, "cmv-dev-certificates", settings, SYNTHETIC_ZONE) if custom_domain else None
    data = DataStack(app, "cmv-dev-data", environment)
    identity = IdentityStack(app, "cmv-dev-identity", settings)
    stack = AppStack(
        app,
        "cmv-dev-app",
        AppStackInputs(settings, data.tables, identity, certificates.custom_domain if certificates else None),
    )
    apply_boundary(stack)
    return Template.from_stack(identity), Template.from_stack(stack)


def test_identity_stack_dev_separates_confidential_web_and_mobile_clients() -> None:
    identity, _ = _stacks()

    clients = {
        client["Properties"]["ClientName"]: client["Properties"]
        for client in identity.find_resources("AWS::Cognito::UserPoolClient").values()
    }

    identity.has_resource_properties(
        "AWS::Cognito::UserPool",
        {
            "UserPoolTier": "ESSENTIALS",
            "MfaConfiguration": "OFF",
            "UsernameAttributes": ["email"],
            "AliasAttributes": Match.absent(),
            "LambdaConfig": {
                "PreSignUp": Match.any_value(),
                "PreTokenGenerationConfig": {"LambdaArn": Match.any_value(), "LambdaVersion": "V2_0"},
            },
        },
    )
    assert set(clients) == {"cmv-dev-member-web", "cmv-dev-member-mobile"}
    assert all(client["GenerateSecret"] and client["EnableTokenRevocation"] for client in clients.values())
    assert all(client["AllowedOAuthFlowsUserPoolClient"] is False for client in clients.values())
    assert all("ALLOW_ADMIN_USER_PASSWORD_AUTH" in client["ExplicitAuthFlows"] for client in clients.values())
    identity.resource_count_is("AWS::Cognito::UserPoolDomain", 0)


def test_identity_stack_prod_excludes_synthetic_signup_trigger() -> None:
    app = App(context={"aws:cdk:bundling-stacks": []})
    settings = EnvironmentSettings.from_context(app, DeploymentEnvironment.PROD)

    identity = Template.from_stack(IdentityStack(app, "cmv-prod-identity", settings))

    identity.has_resource_properties(
        "AWS::Cognito::UserPool",
        {"LambdaConfig": {"PreSignUp": Match.absent(), "PreTokenGenerationConfig": Match.any_value()}},
    )
    identity.resource_count_is("AWS::Lambda::Function", 1)


def test_identity_cutover_preparation_preserves_old_exports_and_keeps_direct_routes_disabled() -> None:
    identity, app = _stacks(prepare_cutover=True)

    assert {
        "ExportsOutputRefUserPoolMobileClient046093C2693C6546",
        "ExportsOutputRefUserPoolManagedLoginDomain9CBC2EF8CA9526F9",
    } <= identity.to_json()["Outputs"].keys()
    app.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "FunctionName": "cmv-dev-app-bff",
            "Environment": {"Variables": {"IDENTITY_ENABLED": "false"}},
        },
    )


def test_identity_cutover_pause_closes_direct_routes_without_changing_identity_stack() -> None:
    active_identity, _ = _stacks()
    paused_identity, paused_app = _stacks(pause_cutover=True)

    assert paused_identity.to_json() == active_identity.to_json()
    assert paused_app.to_json()["Outputs"]["IdentityCutoverPrepared"]["Value"] == "paused"
    paused_app.has_resource_properties(
        "AWS::Lambda::Function",
        {"FunctionName": "cmv-dev-app-bff", "Environment": {"Variables": {"IDENTITY_ENABLED": "false"}}},
    )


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
    assert routes["ANY /m/{proxy+}"]["AuthorizationScopes"] == ["cmv-api/mobile"]
    assert routes["POST /m/auth/login"].get("AuthorizationType", "NONE") == "NONE"
    assert "ANY /auth/{proxy+}" not in routes
    assert {key for key in routes if key.startswith("POST /m/auth/")} == {
        "POST /m/auth/confirm",
        "POST /m/auth/forgot-password",
        "POST /m/auth/login",
        "POST /m/auth/logout",
        "POST /m/auth/refresh",
        "POST /m/auth/register",
        "POST /m/auth/resend",
        "POST /m/auth/reset-password",
    }
    app.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Runtime": "python3.14",
            "Architectures": ["arm64"],
            "Environment": Match.any_value(),
            "TracingConfig": {"Mode": "Active"},
        },
    )
    app.resource_count_is("AWS::SNS::Subscription", 0)
    app.has_resource_properties(
        "AWS::CloudFront::Distribution",
        {
            "DistributionConfig": Match.object_like(
                {"CacheBehaviors": Match.array_with([Match.object_like({"PathPattern": "/web/*"})])}
            )
        },
    )


def test_app_stack_with_custom_domain_serves_both_hosts_through_alias_records_and_bounded_roles() -> None:
    _, app = _stacks(custom_domain=True)

    records = [record["Properties"] for record in app.find_resources("AWS::Route53::RecordSet").values()]
    roles = app.find_resources("AWS::IAM::Role").values()

    app.has_resource_properties(
        "AWS::CloudFront::Distribution",
        {"DistributionConfig": Match.object_like({"Aliases": ["app-dev.cmvplatform.example"]})},
    )
    app.has_resource_properties("AWS::ApiGatewayV2::DomainName", {"DomainName": "api-dev.cmvplatform.example"})
    api = next(iter(app.find_resources("AWS::ApiGatewayV2::Api").values()))
    distribution_id = next(iter(app.find_resources("AWS::CloudFront::Distribution")))
    bucket_policy = next(iter(app.find_resources("AWS::S3::BucketPolicy").values()))
    assert api["Properties"]["DisableExecuteApiEndpoint"] is True
    assert distribution_id in api["DependsOn"]
    assert "s3:ListBucket" in json.dumps(bucket_policy["Properties"]["PolicyDocument"])
    app.has_resource_properties(
        "AWS::CloudFront::Distribution",
        {
            "DistributionConfig": Match.object_like(
                {"Origins": Match.array_with([Match.object_like({"DomainName": "api-dev.cmvplatform.example"})])}
            )
        },
    )
    assert sorted((record["Name"], record["Type"]) for record in records) == [
        ("api-dev.cmvplatform.example.", "A"),
        ("app-dev.cmvplatform.example.", "A"),
        ("app-dev.cmvplatform.example.", "AAAA"),
    ]
    assert all(record["HostedZoneId"] == SYNTHETIC_ZONE for record in records)
    assert all("cmv-platform-boundary" in json.dumps(role["Properties"]["PermissionsBoundary"]) for role in roles)


def test_app_stack_alerts_the_configured_email_on_api_server_errors_in_production() -> None:
    _, app = _stacks(environment=DeploymentEnvironment.PROD, alarm_email="alerts@cmvplatform.example")

    topic_id = next(iter(app.find_resources("AWS::SNS::Topic", {"Properties": {"TopicName": "cmv-prod-alarms"}})))

    app.has_resource_properties(
        "AWS::CloudWatch::Alarm",
        {
            "AlarmName": "cmv-prod-api-5xx",
            "MetricName": "5xx",
            "Statistic": "Sum",
            "Period": 300,
            "Threshold": 1,
            "ComparisonOperator": "GreaterThanOrEqualToThreshold",
            "TreatMissingData": "notBreaching",
            "AlarmActions": [{"Ref": topic_id}],
        },
    )
    app.has_resource_properties(
        "AWS::SNS::Subscription",
        {"Protocol": "email", "Endpoint": "alerts@cmvplatform.example", "TopicArn": {"Ref": topic_id}},
    )


def _environment(template: Template, function_name: str) -> set[str]:
    functions = template.find_resources("AWS::Lambda::Function", {"Properties": {"FunctionName": function_name}})
    return {name for function in functions.values() for name in function["Properties"]["Environment"]["Variables"]}


def test_app_stack_relays_the_enrollment_outbox_to_a_process_queue_with_dead_letters() -> None:
    _, app = _stacks()

    queues = {
        queue["Properties"]["QueueName"]: queue["Properties"]
        for queue in app.find_resources("AWS::SQS::Queue").values()
    }
    mappings = [mapping["Properties"] for mapping in app.find_resources("AWS::Lambda::EventSourceMapping").values()]
    alarms = sorted(alarm["Properties"]["AlarmName"] for alarm in app.find_resources("AWS::CloudWatch::Alarm").values())
    stream_mapping = next(mapping for mapping in mappings if "StartingPosition" in mapping)

    assert sorted(queues) == [
        "cmv-dev-organizations-process",
        "cmv-dev-organizations-process-dlq",
        "cmv-dev-organizations-relay-dlq",
    ]
    assert queues["cmv-dev-organizations-process"]["RedrivePolicy"]["maxReceiveCount"] == 5
    assert all(mapping["FunctionResponseTypes"] == ["ReportBatchItemFailures"] for mapping in mappings)
    assert json.loads(stream_mapping["FilterCriteria"]["Filters"][0]["Pattern"]) == {
        "eventName": ["INSERT"],
        "dynamodb": {"Keys": {"pk": {"S": [{"prefix": "OUTBOX#"}]}}},
    }
    assert "OnFailure" in stream_mapping["DestinationConfig"]
    assert alarms == ["cmv-dev-organizations-process-dlq", "cmv-dev-organizations-relay-dlq"]
    assert _environment(app, "cmv-dev-organizations-relay") == {
        "ENVIRONMENT",
        "POWERTOOLS_SERVICE_NAME",
        "PROCESS_QUEUE_URL",
    }
    assert {"TABLE_NAME", "PEOPLE_PROCESS_FUNCTION"} <= _environment(app, "cmv-dev-organizations-process")
    app.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "FunctionName": "cmv-dev-app-bff",
            "Environment": {
                "Variables": Match.object_like(
                    {"ORGANIZATIONS_FUNCTION": Match.any_value(), "PEOPLE_FUNCTION": Match.any_value()}
                )
            },
        },
    )


def test_environment_settings_reject_a_hosted_zone_without_parent_domain() -> None:
    app = App(context={"hostedZoneId": SYNTHETIC_ZONE, "parentDomain": ""})

    with pytest.raises(ValueError, match="parentDomain"):
        EnvironmentSettings.from_context(app, DeploymentEnvironment.DEV)
