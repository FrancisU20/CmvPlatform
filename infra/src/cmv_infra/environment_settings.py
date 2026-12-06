from dataclasses import dataclass

from constructs import Construct

from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.resource_name import resource_name

HOSTED_ZONE_CONTEXT = "hostedZoneId"
COGNITO_DOMAIN_CONTEXT = "cognitoDomainPrefix"
PARENT_DOMAIN_CONTEXT = "parentDomain"
GITHUB_REPOSITORY_CONTEXT = "githubRepository"
ALARM_EMAIL_CONTEXT = "alarmEmail"
PLACEHOLDER_PARENT_DOMAIN = "cmvplatform.example"
MOBILE_CALLBACK_URL = "cmvplatform://auth/callback"
MOBILE_LOGOUT_URL = "cmvplatform://"
DEPLOY_BRANCH = "master"
BOOTSTRAP_QUALIFIER = "cmvplat"
PROJECT_TAG_KEY = "Project"
PROJECT_TAG_VALUE = "CmvPlatform"


@dataclass(frozen=True)
class EnvironmentSettings:
    environment: DeploymentEnvironment
    parent_domain: str
    app_host: str
    api_host: str
    cognito_domain_prefix: str
    hosted_zone_id: str | None
    github_repository: str | None
    alarm_email: str | None = None

    @property
    def app_origin(self) -> str:
        return f"https://{self.app_host}"

    @property
    def session_keys_parameter(self) -> str:
        return f"/cmv/{self.environment}/app-bff/session-keys"

    @classmethod
    def from_context(cls, scope: Construct, environment: DeploymentEnvironment) -> EnvironmentSettings:
        context = scope.node.try_get_context
        if context(HOSTED_ZONE_CONTEXT) and not context(PARENT_DOMAIN_CONTEXT):
            raise ValueError(f"{PARENT_DOMAIN_CONTEXT} is required when {HOSTED_ZONE_CONTEXT} is set")
        parent_domain = context(PARENT_DOMAIN_CONTEXT) or PLACEHOLDER_PARENT_DOMAIN
        return cls(
            environment=environment,
            parent_domain=parent_domain,
            app_host=f"{resource_name(environment, 'app')}.{parent_domain}",
            api_host=f"{resource_name(environment, 'api')}.{parent_domain}",
            cognito_domain_prefix=context(COGNITO_DOMAIN_CONTEXT) or resource_name(environment, "platform"),
            hosted_zone_id=context(HOSTED_ZONE_CONTEXT),
            github_repository=context(GITHUB_REPOSITORY_CONTEXT),
            alarm_email=context(ALARM_EMAIL_CONTEXT) or None,
        )
