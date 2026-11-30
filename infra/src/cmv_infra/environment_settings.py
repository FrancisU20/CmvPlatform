from dataclasses import dataclass

from constructs import Construct

from cmv_infra.deployment_environment import DeploymentEnvironment
from cmv_infra.resource_name import resource_name

APP_CERTIFICATE_CONTEXT = "appCertificateArn"
API_CERTIFICATE_CONTEXT = "apiCertificateArn"
COGNITO_DOMAIN_CONTEXT = "cognitoDomainPrefix"
MOBILE_CALLBACK_URL = "cmvplatform://auth/callback"
MOBILE_LOGOUT_URL = "cmvplatform://"


@dataclass(frozen=True)
class EnvironmentSettings:
    environment: DeploymentEnvironment
    app_host: str
    api_host: str
    cognito_domain_prefix: str
    app_certificate_arn: str | None
    api_certificate_arn: str | None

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
            app_host=f"{resource_name(environment, 'app')}.codelabs.com",
            api_host=f"{resource_name(environment, 'api')}.codelabs.com",
            cognito_domain_prefix=context(COGNITO_DOMAIN_CONTEXT) or resource_name(environment, "platform"),
            app_certificate_arn=context(APP_CERTIFICATE_CONTEXT),
            api_certificate_arn=context(API_CERTIFICATE_CONTEXT),
        )
