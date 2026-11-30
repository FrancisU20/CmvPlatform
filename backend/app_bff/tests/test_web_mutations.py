import json

import pytest
from app_bff_doubles.bff_harness import APP_ORIGIN, BffHarness, header


@pytest.mark.parametrize(
    ("origin", "csrf_valid", "code"),
    [("https://evil.example.test", True, "ORIGIN_REJECTED"), (APP_ORIGIN, False, "CSRF_REJECTED")],
)
def test_logout_invalid_origin_or_csrf_rejects_and_keeps_session(
    harness: BffHarness, origin: str, csrf_valid: bool, code: str
) -> None:
    secret = harness.login()
    csrf = harness.csrf(secret) if csrf_valid else "k1.forged"
    cookies = [f"__Host-cmv_session={secret}"]

    rejected = harness.call("POST", "/auth/logout", cookies=cookies, headers={"origin": origin, "x-csrf-token": csrf})

    assert rejected["statusCode"] == 403
    assert json.loads(str(rejected["body"]))["code"] == code
    assert harness.call("GET", "/web/session", cookies=cookies)["statusCode"] == 200


@pytest.mark.parametrize(("accept", "status"), [("application/json", 200), ("text/html", 302)])
def test_logout_valid_request_revokes_refresh_token_and_returns_managed_login_logout(
    harness: BffHarness, accept: str, status: int
) -> None:
    secret = harness.login()
    cookies = [f"__Host-cmv_session={secret}"]
    headers = {"origin": APP_ORIGIN, "x-csrf-token": harness.csrf(secret), "accept": accept}

    logged_out = harness.call("POST", "/auth/logout", cookies=cookies, headers=headers)

    location = json.loads(str(logged_out["body"]))["logoutUrl"] if status == 200 else header(logged_out, "Location")
    assert logged_out["statusCode"] == status
    assert location == "https://login.cmv.test/logout"
    assert harness.identity.revoked_tokens == ["synthetic-code-1-refresh"]
    assert harness.call("GET", "/web/session", cookies=cookies)["statusCode"] == 401
