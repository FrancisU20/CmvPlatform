from typing import Final

from aws_cdk import Stack, Tags
from aws_cdk import aws_iam as iam
from constructs import Construct

from cmv_infra.environment_settings import (
    BOOTSTRAP_QUALIFIER,
    DEPLOY_BRANCH,
    GITHUB_REPOSITORY,
    EnvironmentSettings,
)

GITHUB_OIDC_HOST: Final = "token.actions.githubusercontent.com"
DEPLOY_ROLE_NAME: Final = "cmv-platform-deploy"


class DeployAccessStack(Stack):
    def __init__(self, scope: Construct, stack_id: str, settings: EnvironmentSettings) -> None:
        super().__init__(scope, stack_id)
        provider = iam.OpenIdConnectProvider.from_open_id_connect_provider_arn(
            self,
            "GitHubOidc",
            self.format_arn(service="iam", region="", resource="oidc-provider", resource_name=GITHUB_OIDC_HOST),
        )
        self.role = iam.Role(
            self,
            "DeployRole",
            role_name=DEPLOY_ROLE_NAME,
            assumed_by=iam.WebIdentityPrincipal(
                provider.open_id_connect_provider_arn,
                conditions={
                    "StringEquals": {
                        f"{GITHUB_OIDC_HOST}:aud": "sts.amazonaws.com",
                        f"{GITHUB_OIDC_HOST}:sub": f"repo:{GITHUB_REPOSITORY}:ref:refs/heads/{DEPLOY_BRANCH}",
                    }
                },
            ),
        )
        self.role.add_to_policy(
            iam.PolicyStatement(
                actions=["sts:AssumeRole"],
                resources=[
                    self.format_arn(
                        service="iam", region="", resource="role", resource_name=f"cdk-{BOOTSTRAP_QUALIFIER}-*"
                    )
                ],
            )
        )
        Tags.of(self).add("Project", "CmvPlatform")
        Tags.of(self).add("Environment", settings.environment)
