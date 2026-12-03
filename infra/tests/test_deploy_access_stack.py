from aws_cdk import App
from aws_cdk.assertions import Template
from cmv_infra.deploy_access_stack import DeployAccessStack
from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.environment_settings import EnvironmentSettings

SYNTHETIC_REPOSITORY = "example-owner/example-repo"


def test_deploy_access_stack_role_trusts_only_master_and_assumes_only_own_bootstrap_roles() -> None:
    app = App()
    template = Template.from_stack(
        DeployAccessStack(
            app,
            "cmv-dev-deploy-access",
            EnvironmentSettings.from_context(app, DeploymentEnvironment.DEV),
            SYNTHETIC_REPOSITORY,
        )
    )

    role = next(iter(template.find_resources("AWS::IAM::Role").values()))["Properties"]
    policy = next(iter(template.find_resources("AWS::IAM::Policy").values()))["Properties"]["PolicyDocument"]

    conditions = role["AssumeRolePolicyDocument"]["Statement"][0]["Condition"]["StringEquals"]
    assert conditions["token.actions.githubusercontent.com:sub"] == f"repo:{SYNTHETIC_REPOSITORY}:ref:refs/heads/master"
    assert policy["Statement"][0]["Action"] == "sts:AssumeRole"
    assert "cdk-cmvplat-*" in str(policy["Statement"][0]["Resource"])
