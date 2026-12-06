import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

DEFAULT_POST_LOGIN_PATH: Final = "/"


@dataclass(frozen=True)
class BffSettings:
    environment: str
    region: str
    table_name: str
    user_pool_id: str
    web_client_id: str
    mobile_client_id: str
    cognito_domain: str
    app_origin: str
    session_keys_parameter: str
    post_login_path: str
    organizations_function: str
    people_function: str

    @classmethod
    def from_environment(cls, variables: Mapping[str, str] = os.environ) -> BffSettings:
        return cls(
            environment=variables["ENVIRONMENT"],
            region=variables["AWS_REGION"],
            table_name=variables["TABLE_NAME"],
            user_pool_id=variables["USER_POOL_ID"],
            web_client_id=variables["WEB_CLIENT_ID"],
            mobile_client_id=variables["MOBILE_CLIENT_ID"],
            cognito_domain=variables["COGNITO_DOMAIN"],
            app_origin=variables["APP_ORIGIN"],
            session_keys_parameter=variables["SESSION_KEYS_PARAMETER"],
            post_login_path=variables.get("POST_LOGIN_PATH", DEFAULT_POST_LOGIN_PATH),
            organizations_function=variables["ORGANIZATIONS_FUNCTION"],
            people_function=variables["PEOPLE_FUNCTION"],
        )
