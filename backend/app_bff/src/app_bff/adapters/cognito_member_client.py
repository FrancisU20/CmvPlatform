import base64
import hashlib
import hmac
from collections.abc import Callable
from functools import cached_property
from typing import TYPE_CHECKING, Final

from botocore.exceptions import BotoCoreError, ClientError

from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.application.ports.clock import Clock
from app_bff.domain.token_set import TokenSet

if TYPE_CHECKING:
    from mypy_boto3_cognito_idp.client import CognitoIdentityProviderClient
    from mypy_boto3_cognito_idp.type_defs import AuthenticationResultTypeTypeDef


REJECTION_CODES: Final = frozenset(
    {
        "AliasExistsException",
        "CodeMismatchException",
        "ExpiredCodeException",
        "InvalidParameterException",
        "InvalidPasswordException",
        "NotAuthorizedException",
        "PasswordHistoryPolicyViolationException",
        "PasswordResetRequiredException",
        "UserLambdaValidationException",
        "UserNotConfirmedException",
        "UserNotFoundException",
        "UsernameExistsException",
    }
)


DELIVERY_REJECTION_CODES: Final = frozenset({"CodeDeliveryFailureException", "LimitExceededException"})


def _cognito_call[Reply](call: Callable[[], Reply], *, requests_delivery: bool = False) -> Reply:
    try:
        return call()
    except ClientError as error:
        code = error.response.get("Error", {}).get("Code")
        if code in REJECTION_CODES or (requests_delivery and code in DELIVERY_REJECTION_CODES):
            raise IdentityRejectedError from None
        raise IdentityUnavailableError from None
    except BotoCoreError:
        raise IdentityUnavailableError from None


class CognitoMemberClient:
    def __init__(self, client: CognitoIdentityProviderClient, pool_id: str, client_id: str, clock: Clock) -> None:
        self._client = client
        self._pool_id = pool_id
        self._client_id = client_id
        self._clock = clock

    def register(self, email: str, password: str) -> None:
        _cognito_call(
            lambda: self._client.sign_up(
                ClientId=self._client_id,
                SecretHash=self._secret_hash(email),
                Username=email,
                Password=password,
                UserAttributes=[{"Name": "email", "Value": email}],
            ),
            requests_delivery=True,
        )

    def confirm(self, email: str, code: str) -> None:
        _cognito_call(
            lambda: self._client.confirm_sign_up(
                ClientId=self._client_id,
                SecretHash=self._secret_hash(email),
                Username=email,
                ConfirmationCode=code,
                ForceAliasCreation=False,
            )
        )

    def resend(self, email: str) -> None:
        _cognito_call(
            lambda: self._client.resend_confirmation_code(
                ClientId=self._client_id,
                SecretHash=self._secret_hash(email),
                Username=email,
            ),
            requests_delivery=True,
        )

    def request_password_reset(self, email: str) -> None:
        _cognito_call(
            lambda: self._client.forgot_password(
                ClientId=self._client_id,
                SecretHash=self._secret_hash(email),
                Username=email,
            ),
            requests_delivery=True,
        )

    def reset_password(self, email: str, code: str, password: str) -> None:
        _cognito_call(
            lambda: self._client.confirm_forgot_password(
                ClientId=self._client_id,
                SecretHash=self._secret_hash(email),
                Username=email,
                ConfirmationCode=code,
                Password=password,
            )
        )

    def login(self, email: str, password: str) -> TokenSet:
        reply = _cognito_call(
            lambda: self._client.admin_initiate_auth(
                UserPoolId=self._pool_id,
                ClientId=self._client_id,
                AuthFlow="ADMIN_USER_PASSWORD_AUTH",
                AuthParameters={"USERNAME": email, "PASSWORD": password, "SECRET_HASH": self._secret_hash(email)},
            )
        )
        if "AuthenticationResult" not in reply:
            raise IdentityRejectedError
        return self._tokens(reply["AuthenticationResult"], None)

    def refresh(self, refresh_token: str) -> TokenSet:
        reply = _cognito_call(
            lambda: self._client.get_tokens_from_refresh_token(
                ClientId=self._client_id,
                ClientSecret=self._secret,
                RefreshToken=refresh_token,
            )
        )
        return self._tokens(reply["AuthenticationResult"], refresh_token)

    def revoke(self, refresh_token: str) -> None:
        _cognito_call(
            lambda: self._client.revoke_token(
                ClientId=self._client_id,
                ClientSecret=self._secret,
                Token=refresh_token,
            )
        )

    def sign_out_everywhere(self, account_id: str) -> None:
        _cognito_call(
            lambda: self._client.admin_user_global_sign_out(
                UserPoolId=self._pool_id,
                Username=account_id,
            )
        )

    @cached_property
    def _secret(self) -> str:
        reply = _cognito_call(
            lambda: self._client.describe_user_pool_client(
                UserPoolId=self._pool_id,
                ClientId=self._client_id,
            )
        )
        secret = reply["UserPoolClient"].get("ClientSecret")
        if not secret:
            raise IdentityUnavailableError
        return secret

    def _secret_hash(self, email: str) -> str:
        digest = hmac.digest(self._secret.encode(), (email + self._client_id).encode(), hashlib.sha256)
        return base64.b64encode(digest).decode("ascii")

    def _tokens(self, issued: AuthenticationResultTypeTypeDef, original_refresh: str | None) -> TokenSet:
        refresh = issued.get("RefreshToken", original_refresh)
        if not refresh:
            raise IdentityUnavailableError
        return TokenSet(
            issued["AccessToken"],
            issued["IdToken"],
            refresh,
            self._clock.now() + issued["ExpiresIn"],
        )
