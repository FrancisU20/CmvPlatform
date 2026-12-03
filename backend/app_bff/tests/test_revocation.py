import json

import pytest
from app_bff_doubles.bff_harness import ACCOUNT_ID, APP_ORIGIN, MOBILE_CLIENT_ID, BffHarness


def _claims(issued_at: int, **overrides: str) -> dict[str, str]:
    claims = {
        "sub": ACCOUNT_ID,
        "client_id": MOBILE_CLIENT_ID,
        "token_use": "access",
        "iat": str(issued_at),
        "exp": str(issued_at + 600),
    }
    return {**claims, **overrides}


def test_revoke_all_web_invalidates_other_sessions_and_unexpired_mobile_token(harness: BffHarness) -> None:
    other_device = harness.login("code-other")
    current = harness.login("code-current")
    mobile_claims = _claims(harness.clock.now())
    harness.clock.current += 30

    revoked = harness.call(
        "POST",
        "/web/session/revoke-all",
        cookies=[f"__Host-cmv_session={current}"],
        headers={"origin": APP_ORIGIN, "x-csrf-token": harness.csrf(current)},
    )

    assert revoked["statusCode"] == 204
    assert harness.identity.signed_out_accounts == [ACCOUNT_ID]
    assert harness.call("GET", "/web/session", cookies=[f"__Host-cmv_session={other_device}"])["statusCode"] == 401
    assert harness.call("GET", "/m/session", claims=mobile_claims)["statusCode"] == 401
    harness.clock.current += 1
    assert harness.call("GET", "/m/session", claims=_claims(harness.clock.now()))["statusCode"] == 200


def test_revoke_all_mobile_rejects_token_issued_in_same_second(harness: BffHarness) -> None:
    claims = _claims(harness.clock.now())

    revoked = harness.call("POST", "/m/session/revoke-all", claims=claims)

    assert revoked["statusCode"] == 204
    assert harness.call("GET", "/m/session", claims=claims)["statusCode"] == 401


@pytest.mark.parametrize("override", [{"client_id": "web-client"}, {"token_use": "id"}])
def test_mobile_session_token_from_other_client_or_use_rejects(harness: BffHarness, override: dict[str, str]) -> None:
    rejected = harness.call("GET", "/m/session", claims=_claims(harness.clock.now(), **override))

    assert rejected["statusCode"] == 401
    assert json.loads(str(rejected["body"]))["code"] == "TOKEN_REJECTED"
