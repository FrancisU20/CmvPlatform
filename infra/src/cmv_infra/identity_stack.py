from typing import Final

from aws_cdk import Duration, RemovalPolicy, Stack, Tags
from aws_cdk import aws_cognito as cognito
from constructs import Construct

from cmv_infra.environment_settings import MOBILE_CALLBACK_URL, MOBILE_LOGOUT_URL, EnvironmentSettings
from cmv_infra.resource_name import resource_name

ACCESS_TOKEN_MINUTES: Final = 10
WEB_REFRESH_HOURS: Final = 12
MOBILE_REFRESH_DAYS: Final = 30
MINIMUM_PASSWORD_LENGTH: Final = 12
SCOPES: Final = [cognito.OAuthScope.OPENID, cognito.OAuthScope.EMAIL, cognito.OAuthScope.PROFILE]


class IdentityStack(Stack):
    def __init__(self, scope: Construct, stack_id: str, settings: EnvironmentSettings) -> None:
        super().__init__(scope, stack_id)
        self.user_pool = self._user_pool(settings)
        self.domain = self.user_pool.add_domain(
            "ManagedLoginDomain",
            cognito_domain=cognito.CognitoDomainOptions(domain_prefix=settings.cognito_domain_prefix),
            managed_login_version=cognito.ManagedLoginVersion.NEWER_MANAGED_LOGIN,
        )
        self.web_client = self._client(
            "WebClient",
            generate_secret=True,
            callback_urls=[f"{settings.app_origin}/auth/callback"],
            logout_urls=[f"{settings.app_origin}/"],
            refresh_token_validity=Duration.hours(WEB_REFRESH_HOURS),
        )
        self.mobile_client = self._client(
            "MobileClient",
            generate_secret=False,
            callback_urls=[MOBILE_CALLBACK_URL],
            logout_urls=[MOBILE_LOGOUT_URL],
            refresh_token_validity=Duration.days(MOBILE_REFRESH_DAYS),
        )
        self._branding("WebBranding", self.web_client)
        self._branding("MobileBranding", self.mobile_client)
        Tags.of(self).add("Project", "CmvPlatform")
        Tags.of(self).add("Environment", settings.environment)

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

    def _client(
        self,
        client_id: str,
        *,
        generate_secret: bool,
        callback_urls: list[str],
        logout_urls: list[str],
        refresh_token_validity: Duration,
    ) -> cognito.UserPoolClient:
        return self.user_pool.add_client(
            client_id,
            generate_secret=generate_secret,
            auth_flows=cognito.AuthFlow(),
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(authorization_code_grant=True),
                scopes=SCOPES,
                callback_urls=callback_urls,
                logout_urls=logout_urls,
            ),
            supported_identity_providers=[cognito.UserPoolClientIdentityProvider.COGNITO],
            access_token_validity=Duration.minutes(ACCESS_TOKEN_MINUTES),
            id_token_validity=Duration.minutes(ACCESS_TOKEN_MINUTES),
            refresh_token_validity=refresh_token_validity,
            enable_token_revocation=True,
            prevent_user_existence_errors=True,
        )

    def _branding(self, branding_id: str, client: cognito.UserPoolClient) -> None:
        branding = cognito.CfnManagedLoginBranding(
            self,
            branding_id,
            user_pool_id=self.user_pool.user_pool_id,
            client_id=client.user_pool_client_id,
            use_cognito_provided_values=True,
        )
        branding.node.add_dependency(self.domain)
