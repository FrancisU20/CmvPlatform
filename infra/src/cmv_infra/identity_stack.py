from typing import Final

from aws_cdk import Duration, RemovalPolicy, Stack, Tags
from aws_cdk import aws_cognito as cognito
from constructs import Construct

from cmv_infra.environment_settings import EnvironmentSettings
from cmv_infra.identity_triggers import MOBILE_CLIENT_COMPONENT, WEB_CLIENT_COMPONENT, add_identity_triggers
from cmv_infra.resource_name import resource_name

ACCESS_TOKEN_MINUTES: Final = 10
WEB_REFRESH_HOURS: Final = 12
MOBILE_REFRESH_DAYS: Final = 30
MINIMUM_PASSWORD_LENGTH: Final = 12
CUTOVER_PREPARATION_CONTEXT: Final = "prepareIdentityCutover"
CUTOVER_PAUSE_CONTEXT: Final = "pauseIdentityCutover"


class IdentityStack(Stack):
    def __init__(self, scope: Construct, stack_id: str, settings: EnvironmentSettings) -> None:
        super().__init__(scope, stack_id)
        self.preparing_cutover = self.node.try_get_context(CUTOVER_PREPARATION_CONTEXT) in {True, "true"}
        self.pausing_cutover = self.node.try_get_context(CUTOVER_PAUSE_CONTEXT) in {True, "true"}
        if self.preparing_cutover and self.pausing_cutover:
            raise ValueError("Identity preparation and pause are separate phases")
        self.user_pool = self._user_pool(settings)
        self.web_client = self._client(
            "WebClient", resource_name(settings.environment, WEB_CLIENT_COMPONENT), Duration.hours(WEB_REFRESH_HOURS)
        )
        self.mobile_client = self._client(
            "DirectMobileClient",
            resource_name(settings.environment, MOBILE_CLIENT_COMPONENT),
            Duration.days(MOBILE_REFRESH_DAYS),
        )
        if self.preparing_cutover:
            self._preserve_legacy_exports(settings)
        add_identity_triggers(Construct(self, "IdentityTriggers"), settings, self.user_pool)
        Tags.of(self).add("Project", "CmvPlatform")
        Tags.of(self).add("Environment", settings.environment)

    @property
    def direct_identity_enabled(self) -> bool:
        return not (self.preparing_cutover or self.pausing_cutover)

    @property
    def cutover_marker(self) -> str:
        if self.pausing_cutover:
            return "paused"
        return str(self.preparing_cutover).lower()

    def _user_pool(self, settings: EnvironmentSettings) -> cognito.UserPool:
        return cognito.UserPool(
            self,
            "UserPool",
            user_pool_name=resource_name(settings.environment, "members"),
            feature_plan=cognito.FeaturePlan.ESSENTIALS,
            self_sign_up_enabled=True,
            sign_in_aliases=cognito.SignInAliases(email=True),
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            standard_attributes=cognito.StandardAttributes(
                email=cognito.StandardAttribute(required=True, mutable=True)
            ),
            password_policy=cognito.PasswordPolicy(min_length=MINIMUM_PASSWORD_LENGTH),
            account_recovery=cognito.AccountRecovery.EMAIL_ONLY,
            mfa=cognito.Mfa.OFF,
            deletion_protection=True,
            removal_policy=RemovalPolicy.RETAIN,
        )

    def _client(self, logical_name: str, client_name: str, refresh_lifetime: Duration) -> cognito.UserPoolClient:
        return self.user_pool.add_client(
            logical_name,
            user_pool_client_name=client_name,
            generate_secret=True,
            auth_flows=cognito.AuthFlow(admin_user_password=True),
            disable_o_auth=True,
            access_token_validity=Duration.minutes(ACCESS_TOKEN_MINUTES),
            id_token_validity=Duration.minutes(ACCESS_TOKEN_MINUTES),
            refresh_token_validity=refresh_lifetime,
            enable_token_revocation=True,
            prevent_user_existence_errors=True,
        )

    def _preserve_legacy_exports(self, settings: EnvironmentSettings) -> None:
        domain = self.user_pool.add_domain(
            "ManagedLoginDomain",
            cognito_domain=cognito.CognitoDomainOptions(domain_prefix=settings.cognito_domain_prefix),
            managed_login_version=cognito.ManagedLoginVersion.NEWER_MANAGED_LOGIN,
        )
        mobile = self.user_pool.add_client(
            "MobileClient",
            generate_secret=False,
            disable_o_auth=True,
            auth_flows=cognito.AuthFlow(user_srp=False),
            prevent_user_existence_errors=True,
        )
        self.export_value(domain.domain_name)
        self.export_value(mobile.user_pool_client_id)
