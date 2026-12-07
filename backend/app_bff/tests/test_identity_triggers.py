import pytest
from app_bff.entrypoints import dev_signup_trigger, mobile_scope_trigger
from app_bff.entrypoints.cognito_trigger_event import CognitoTriggerEvent


def _event(email: str, source: str = "PreSignUp_SignUp") -> CognitoTriggerEvent:
    return {
        "version": "2",
        "triggerSource": source,
        "userPoolId": "synthetic-pool",
        "callerContext": {"clientId": "synthetic-client"},
        "request": {"userAttributes": {"email": email}},
        "response": {},
    }


@pytest.mark.parametrize(
    ("environment", "email", "allowed"),
    [
        ("dev", "account@cmvplatform.example", True),
        ("dev", "account@another.example", False),
        ("dev", "Account@cmvplatform.example", False),
        ("prod", "account@cmvplatform.example", False),
    ],
)
def test_dev_signup_only_confirms_canonical_synthetic_email(
    monkeypatch: pytest.MonkeyPatch, environment: str, email: str, allowed: bool
) -> None:
    monkeypatch.setenv("ENVIRONMENT", environment)
    monkeypatch.setenv("DIRECT_WEB_CLIENT_NAME", "member-web")
    monkeypatch.setenv("DIRECT_MOBILE_CLIENT_NAME", "member-mobile")
    monkeypatch.setattr(dev_signup_trigger, "confidential_client_name", lambda pool, client: "member-web")
    signup = _event(email)

    if not allowed:
        with pytest.raises(ValueError, match="Registration not available"):
            dev_signup_trigger.lambda_handler(signup, None)
        return

    signed = dev_signup_trigger.lambda_handler(signup, None)
    assert signed["response"] == {"autoConfirmUser": True, "autoVerifyEmail": True}


def test_mobile_scope_for_confidential_mobile_client_removes_cognito_self_service(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DIRECT_MOBILE_CLIENT_NAME", "member-mobile")
    monkeypatch.setattr(mobile_scope_trigger, "confidential_client_name", lambda pool, client: "member-mobile")

    customized = mobile_scope_trigger.lambda_handler(_event("demo@cmvplatform.example"), None)

    assert customized["response"] == {
        "claimsAndScopeOverrideDetails": {
            "accessTokenGeneration": {
                "scopesToAdd": ["cmv-api/mobile"],
                "scopesToSuppress": ["aws.cognito.signin.user.admin"],
            },
        }
    }
