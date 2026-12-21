import json

from aws_cdk import App
from aws_cdk.assertions import Template
from cmv_infra.deploy_access_stack import DeployAccessStack
from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.environment_settings import EnvironmentSettings

SYNTHETIC_REPOSITORY = "example-owner@1/example-repo@2"
SYNTHETIC_ZONE = "Z0000000000000EXAMPLE"


def _template() -> Template:
    app = App(
        context={
            "githubRepository": SYNTHETIC_REPOSITORY,
            "hostedZoneId": SYNTHETIC_ZONE,
            "parentDomain": "cmvplatform.example",
        }
    )
    settings = EnvironmentSettings.from_context(app, DeploymentEnvironment.DEV)
    return Template.from_stack(DeployAccessStack(app, "cmv-platform-access", settings))


def _policy(template: Template, name: str) -> str:
    return json.dumps(
        next(
            policy["Properties"]["PolicyDocument"]
            for policy in template.find_resources("AWS::IAM::ManagedPolicy").values()
            if policy["Properties"]["ManagedPolicyName"] == name
        )
    )


def test_deploy_role_trusts_only_master_and_can_only_assume_own_bootstrap_roles_and_publish_the_web() -> None:
    template = _template()

    role = next(iter(template.find_resources("AWS::IAM::Role").values()))["Properties"]
    statements = next(iter(template.find_resources("AWS::IAM::Policy").values()))["Properties"]["PolicyDocument"]
    conditions = role["AssumeRolePolicyDocument"]["Statement"][0]["Condition"]["StringEquals"]
    actions = sorted(json.dumps(statement["Action"]) for statement in statements["Statement"])

    assert conditions == {
        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
        "token.actions.githubusercontent.com:sub": f"repo:{SYNTHETIC_REPOSITORY}:ref:refs/heads/master",
    }
    assert actions == [
        '"cloudformation:DescribeStacks"',
        '"cloudfront:CreateInvalidation"',
        '"s3:ListBucket"',
        '"sts:AssumeRole"',
        '["s3:PutObject", "s3:DeleteObject"]',
    ]
    assert "cdk-cmvplat-*" in json.dumps(statements)


def test_execution_policy_bounds_new_roles_and_limits_dns_to_platform_records() -> None:
    execution = _policy(_template(), "cmv-platform-cfn-execution")

    assert '"iam:PermissionsBoundary"' in execution
    assert (
        '["app-dev.cmvplatform.example", "api-dev.cmvplatform.example",'
        ' "_*.app-dev.cmvplatform.example", "_*.api-dev.cmvplatform.example"]'
    ) in execution
    assert f"hostedzone/{SYNTHETIC_ZONE}" in execution
    assert '"Effect": "Deny"' in execution
    assert "AdministratorAccess" not in execution
    assert ":alarm:cmv-dev-*" in execution
    assert '"sns:*"' in execution
    assert ":event-source-mapping:*" in execution
    assert '"logger.cloudfront.amazonaws.com"' in execution


def test_bootstrap_boundary_limits_cloudformation_to_platform_stacks() -> None:
    boundary = _policy(_template(), "cmv-platform-bootstrap-boundary")

    assert '"NotAction": "cloudformation:*"' in boundary
    assert "stack/cmv-dev-*/*" in boundary
    assert "stack/CDKToolkit-cmvplat/*" in boundary


def test_application_boundary_lets_stream_consumers_list_streams() -> None:
    boundary = _policy(_template(), "cmv-platform-boundary")

    assert '"Action": "dynamodb:ListStreams"' in boundary
