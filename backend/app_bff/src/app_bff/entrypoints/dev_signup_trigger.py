import os
from typing import Final

from app_bff.entrypoints.cognito_client_channel import confidential_client_name
from app_bff.entrypoints.cognito_trigger_event import CognitoTriggerEvent

DEV_ENVIRONMENT: Final = "dev"
SYNTHETIC_DOMAIN: Final = "cmvplatform.example"
SIGNUP_SOURCE: Final = "PreSignUp_SignUp"


def lambda_handler(event: CognitoTriggerEvent, _context: object) -> CognitoTriggerEvent:
    email = event["request"]["userAttributes"].get("email", "")
    local, separator, domain = email.partition("@")
    if (
        os.environ["ENVIRONMENT"] != DEV_ENVIRONMENT
        or event["triggerSource"] != SIGNUP_SOURCE
        or not separator
        or not local
        or domain != SYNTHETIC_DOMAIN
        or email != email.strip().lower()
    ):
        raise ValueError("Registration not available")
    client_name = confidential_client_name(event["userPoolId"], event["callerContext"]["clientId"])
    if client_name not in {os.environ["DIRECT_WEB_CLIENT_NAME"], os.environ["DIRECT_MOBILE_CLIENT_NAME"]}:
        raise ValueError("Registration not available")
    event["response"] |= {"autoConfirmUser": True, "autoVerifyEmail": True}
    return event
