import json

import pytest
from app_bff.domain.session_policy import REFRESH_TOKEN_MAX_LIFETIME_SECONDS
from app_bff_doubles.bff_harness import ACCOUNT_ID, APP_ORIGIN, EDGE_HEADERS, MOBILE_CLIENT_ID, BffHarness, set_cookies


def _claims(issued_at: int, **overrides: str) -> dict[str, str]:
    claims = {
        "sub": ACCOUNT_ID,
        "client_id": MOBILE_CLIENT_ID,
        "token_use": "access",
        "iat": str(issued_at),
        "auth_time": str(issued_at),
        "origin_jti": "synthetic-family",
        "scope": "cmv-api/mobile",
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


def test_mobile_session_token_after_family_lifetime_rejects_even_when_jwt_is_current(harness: BffHarness) -> None:
    authenticated = harness.clock.now()
    harness.clock.current += REFRESH_TOKEN_MAX_LIFETIME_SECONDS
    renewed = _claims(harness.clock.now(), auth_time=str(authenticated))

    rejected = harness.call("GET", "/m/session", claims=renewed)

    assert rejected["statusCode"] == 401


def test_web_login_authenticated_before_global_revocation_cannot_open_session(harness: BffHarness) -> None:
    original_authentication = harness.clock.now()
    harness.call("POST", "/m/session/revoke-all", claims=_claims(original_authentication))
    harness.clock.current += 2
    harness.verifier.authenticated_at = original_authentication
    binder, csrf = harness.identity_challenge()

    rejected = harness.call(
        "POST",
        "/web/auth/login",
        cookies=[f"__Host-cmv_identity={binder}"],
        headers=EDGE_HEADERS | {"origin": APP_ORIGIN, "x-csrf-token": csrf, "content-type": "application/json"},
        body=json.dumps({"email": "demo@cmvplatform.example", "password": "synthetic-credential"}),
    )

    assert rejected["statusCode"] == 401
    assert not any(value.startswith("__Host-cmv_session=") for value in set_cookies(rejected))
