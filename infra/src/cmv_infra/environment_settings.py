from dataclasses import dataclass

from constructs import Construct

from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.resource_name import resource_name

HOSTED_ZONE_CONTEXT = "hostedZoneId"
COGNITO_DOMAIN_CONTEXT = "cognitoDomainPrefix"
PARENT_DOMAIN = "codelabs.com"
MOBILE_CALLBACK_URL = "cmvplatform://auth/callback"
MOBILE_LOGOUT_URL = "cmvplatform://"
GITHUB_REPOSITORY = "FrancisU20/CmvPlatform"
DEPLOY_BRANCH = "master"
BOOTSTRAP_QUALIFIER = "cmvplat"


@dataclass(frozen=True)
class EnvironmentSettings:
    environment: DeploymentEnvironment
    app_host: str
    api_host: str
    cognito_domain_prefix: str
    hosted_zone_id: str | None

    @property
    def app_origin(self) -> str:
        return f"https://{self.app_host}"

    @property
    def session_keys_parameter(self) -> str:
        return f"/cmv/{self.environment}/app-bff/session-keys"

    @classmethod
    def from_context(cls, scope: Construct, environment: DeploymentEnvironment) -> EnvironmentSettings:
        context = scope.node.try_get_context
        return cls(
            environment=environment,
            app_host=f"{resource_name(environment, 'app')}.{PARENT_DOMAIN}",
            api_host=f"{resource_name(environment, 'api')}.{PARENT_DOMAIN}",
            cognito_domain_prefix=context(COGNITO_DOMAIN_CONTEXT) or resource_name(environment, "platform"),
            hosted_zone_id=context(HOSTED_ZONE_CONTEXT),
        )
