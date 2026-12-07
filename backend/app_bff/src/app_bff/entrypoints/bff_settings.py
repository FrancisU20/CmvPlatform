import os
from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class BffSettings:
    environment: str
    region: str
    table_name: str
    user_pool_id: str
    web_client_id: str
    mobile_client_id: str
    app_origin: str
    edge_origin_proof: str = field(repr=False)
    identity_enabled: bool
    session_keys_parameter: str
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
            app_origin=variables["APP_ORIGIN"],
            edge_origin_proof=variables["EDGE_ORIGIN_PROOF"],
            identity_enabled=variables["IDENTITY_ENABLED"] == "true",
            session_keys_parameter=variables["SESSION_KEYS_PARAMETER"],
            organizations_function=variables["ORGANIZATIONS_FUNCTION"],
            people_function=variables["PEOPLE_FUNCTION"],
        )
