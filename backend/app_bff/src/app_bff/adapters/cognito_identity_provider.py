import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from functools import cached_property
from http import HTTPStatus
from typing import TYPE_CHECKING, Final

from botocore.exceptions import BotoCoreError, ClientError

from app_bff.adapters.cognito_settings import CognitoSettings
from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.application.ports.clock import Clock
from app_bff.domain.token_set import TokenSet

if TYPE_CHECKING:
    from mypy_boto3_cognito_idp.client import CognitoIdentityProviderClient


REQUEST_TIMEOUT_SECONDS: Final = 5
SCOPES: Final = "openid email profile"
FORM_CONTENT_TYPE: Final = "application/x-www-form-urlencoded"
REJECTION_STATUSES: Final = frozenset({HTTPStatus.BAD_REQUEST, HTTPStatus.UNAUTHORIZED})


class CognitoIdentityProvider:
    def __init__(self, settings: CognitoSettings, client: CognitoIdentityProviderClient, clock: Clock) -> None:
        self._settings = settings
        self._client = client
        self._clock = clock

    def authorization_url(self, state: str, nonce: str, code_challenge: str) -> str:
        query = urllib.parse.urlencode(
            {
                "response_type": "code",
                "client_id": self._settings.web_client_id,
                "redirect_uri": self._settings.redirect_uri,
                "scope": SCOPES,
                "state": state,
                "nonce": nonce,
                "code_challenge": code_challenge,
                "code_challenge_method": "S256",
            }
        )
        return f"https://{self._settings.domain}/oauth2/authorize?{query}"

    def exchange_code(self, code: str, code_verifier: str) -> TokenSet:
        issued = self._post(
            "/oauth2/token",
            {
                "grant_type": "authorization_code",
                "client_id": self._settings.web_client_id,
                "code": code,
                "redirect_uri": self._settings.redirect_uri,
                "code_verifier": code_verifier,
            },
        )
        return self._token_set(issued, issued["refresh_token"])

    def refresh(self, tokens: TokenSet) -> TokenSet:
        issued = self._post(
            "/oauth2/token",
            {
                "grant_type": "refresh_token",
                "client_id": self._settings.web_client_id,
                "refresh_token": tokens.refresh_token,
            },
        )
        return self._token_set(issued, issued.get("refresh_token", tokens.refresh_token))

    def revoke(self, refresh_token: str) -> None:
        self._post("/oauth2/revoke", {"token": refresh_token, "client_id": self._settings.web_client_id})

    def sign_out_everywhere(self, account_id: str) -> None:
        try:
            self._client.admin_user_global_sign_out(UserPoolId=self._settings.user_pool_id, Username=account_id)
        except self._client.exceptions.UserNotFoundException as error:
            raise IdentityRejectedError from error
        except (BotoCoreError, ClientError) as error:
            raise IdentityUnavailableError from error

    def logout_url(self) -> str:
        query = urllib.parse.urlencode(
            {"client_id": self._settings.web_client_id, "logout_uri": f"{self._settings.app_origin}/"}
        )
        return f"https://{self._settings.domain}/logout?{query}"

    @cached_property
    def _client_secret(self) -> str:
        try:
            described = self._client.describe_user_pool_client(
                UserPoolId=self._settings.user_pool_id, ClientId=self._settings.web_client_id
            )
        except (BotoCoreError, ClientError) as error:
            raise IdentityUnavailableError from error
        return described["UserPoolClient"]["ClientSecret"]

    def _token_set(self, issued: dict[str, str], refresh_token: str) -> TokenSet:
        return TokenSet(
            access_token=issued["access_token"],
            id_token=issued["id_token"],
            refresh_token=refresh_token,
            access_expires_at=self._clock.now() + int(issued["expires_in"]),
        )

    def _post(self, path: str, form: dict[str, str]) -> dict[str, str]:
        credentials = base64.b64encode(f"{self._settings.web_client_id}:{self._client_secret}".encode()).decode()
        request = urllib.request.Request(
            f"https://{self._settings.domain}{path}",
            data=urllib.parse.urlencode(form).encode(),
            headers={"Content-Type": FORM_CONTENT_TYPE, "Authorization": f"Basic {credentials}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                body = response.read()
        except urllib.error.HTTPError as error:
            raise (IdentityRejectedError if error.code in REJECTION_STATUSES else IdentityUnavailableError)() from error
        except (urllib.error.URLError, TimeoutError) as error:
            raise IdentityUnavailableError from error
        issued: dict[str, str | int] = json.loads(body) if body else {}
        return {name: str(value) for name, value in issued.items()}
