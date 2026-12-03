from typing import Final

from aws_cdk import CliCredentialsStackSynthesizer, Stack, Tags
from aws_cdk import aws_iam as iam
from constructs import Construct

from cmv_infra.access_scope import AccessScope
from cmv_infra.bootstrap_boundary_policy import bootstrap_boundary_statements
from cmv_infra.boundary_policy import boundary_statements
from cmv_infra.environment_settings import (
    BOOTSTRAP_QUALIFIER,
    DEPLOY_BRANCH,
    PROJECT_TAG_KEY,
    PROJECT_TAG_VALUE,
    EnvironmentSettings,
)
from cmv_infra.execution_policy import execution_statements
from cmv_infra.resource_name import resource_name

ACCESS_STACK_NAME: Final = "cmv-platform-access"
GITHUB_OIDC_HOST: Final = "token.actions.githubusercontent.com"
DEPLOY_ROLE_NAME: Final = "cmv-platform-deploy"
EXECUTION_POLICY_NAME: Final = "cmv-platform-cfn-execution"
BOUNDARY_POLICY_NAME: Final = "cmv-platform-boundary"
BOOTSTRAP_BOUNDARY_POLICY_NAME: Final = "cmv-platform-bootstrap-boundary"


class DeployAccessStack(Stack):
    def __init__(self, scope: Construct, stack_id: str, settings: EnvironmentSettings) -> None:
        super().__init__(scope, stack_id, synthesizer=CliCredentialsStackSynthesizer(qualifier=BOOTSTRAP_QUALIFIER))
        if settings.github_repository is None or settings.hosted_zone_id is None:
            raise ValueError("githubRepository and hostedZoneId are required for the deploy access stack")
        access = AccessScope(self, settings, settings.hosted_zone_id)
        boundary = iam.ManagedPolicy(
            self, "Boundary", managed_policy_name=BOUNDARY_POLICY_NAME, statements=boundary_statements(access)
        )
        iam.ManagedPolicy(
            self,
            "Execution",
            managed_policy_name=EXECUTION_POLICY_NAME,
            statements=execution_statements(access, boundary.managed_policy_arn),
        )
        iam.ManagedPolicy(
            self,
            "BootstrapBoundary",
            managed_policy_name=BOOTSTRAP_BOUNDARY_POLICY_NAME,
            statements=bootstrap_boundary_statements(access),
        )
        self.role = self._deploy_role(settings.github_repository)
        self._grant_publication(access)
        Tags.of(self).add(PROJECT_TAG_KEY, PROJECT_TAG_VALUE)
        Tags.of(self).add("Environment", settings.environment)

    def _deploy_role(self, github_repository: str) -> iam.Role:
        provider = iam.OpenIdConnectProvider.from_open_id_connect_provider_arn(
            self,
            "GitHubOidc",
            self.format_arn(service="iam", region="", resource="oidc-provider", resource_name=GITHUB_OIDC_HOST),
        )
        role = iam.Role(
            self,
            "DeployRole",
            role_name=DEPLOY_ROLE_NAME,
            assumed_by=iam.WebIdentityPrincipal(
                provider.open_id_connect_provider_arn,
                conditions={
                    "StringEquals": {
                        f"{GITHUB_OIDC_HOST}:aud": "sts.amazonaws.com",
                        f"{GITHUB_OIDC_HOST}:sub": f"repo:{github_repository}:ref:refs/heads/{DEPLOY_BRANCH}",
                    }
                },
            ),
        )
        role.add_to_policy(
            iam.PolicyStatement(
                actions=["sts:AssumeRole"],
                resources=[
                    self.format_arn(
                        service="iam", region="", resource="role", resource_name=f"cdk-{BOOTSTRAP_QUALIFIER}-*"
                    )
                ],
            )
        )
        return role

    def _grant_publication(self, access: AccessScope) -> None:
        web_bucket = f"arn:{self.partition}:s3:::{resource_name(access.settings.environment, 'app')}-*"
        self.role.add_to_policy(
            iam.PolicyStatement(
                actions=["cloudformation:DescribeStacks"],
                resources=[
                    self.format_arn(
                        service="cloudformation", resource="stack", resource_name=f"{access.name_pattern}/*"
                    )
                ],
            )
        )
        self.role.add_to_policy(iam.PolicyStatement(actions=["s3:ListBucket"], resources=[web_bucket]))
        self.role.add_to_policy(
            iam.PolicyStatement(actions=["s3:PutObject", "s3:DeleteObject"], resources=[f"{web_bucket}/*"])
        )
        self.role.add_to_policy(
            iam.PolicyStatement(
                actions=["cloudfront:CreateInvalidation"],
                resources=[
                    self.format_arn(service="cloudfront", region="", resource="distribution", resource_name="*")
                ],
                conditions={"StringEquals": {f"aws:ResourceTag/{PROJECT_TAG_KEY}": PROJECT_TAG_VALUE}},
            )
        )
