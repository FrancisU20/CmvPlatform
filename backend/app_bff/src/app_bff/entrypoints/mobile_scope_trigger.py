import os
from typing import Final

from app_bff.domain.mobile_claims import COGNITO_SELF_SERVICE_SCOPE, MOBILE_API_SCOPE
from app_bff.entrypoints.cognito_client_channel import confidential_client_name
from app_bff.entrypoints.cognito_trigger_event import CognitoTriggerEvent

CLAIMS_EVENT_VERSION: Final = "2"


def lambda_handler(event: CognitoTriggerEvent, _context: object) -> CognitoTriggerEvent:
    if event["version"] != CLAIMS_EVENT_VERSION:
        raise ValueError("Token configuration unavailable")
    client_name = confidential_client_name(event["userPoolId"], event["callerContext"]["clientId"])
    if client_name == os.environ["DIRECT_MOBILE_CLIENT_NAME"]:
        event["response"]["claimsAndScopeOverrideDetails"] = {
            "accessTokenGeneration": {
                "scopesToSuppress": [COGNITO_SELF_SERVICE_SCOPE],
                "scopesToAdd": [MOBILE_API_SCOPE],
            },
        }
    return event
