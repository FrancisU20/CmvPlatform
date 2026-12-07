import json

import pytest
from app_bff.application.web_identity_guard import IDENTITY_CHALLENGE_SECONDS
from app_bff_doubles.bff_harness import APP_ORIGIN, EDGE_HEADERS, BffHarness, HttpResult, cookie_value, set_cookies

LOGIN_BODY = json.dumps({"email": "demo@cmvplatform.example", "password": "synthetic-password"})


def _login(
    harness: BffHarness, binder: str, csrf_token: str, origin: str = APP_ORIGIN, body: str = LOGIN_BODY
) -> HttpResult:
    return harness.call(
        "POST",
        "/web/auth/login",
        body=body,
        headers=EDGE_HEADERS | {"origin": origin, "x-csrf-token": csrf_token, "content-type": "application/json"},
        cookies=[f"__Host-cmv_identity={binder}"] if binder else [],
    )


def test_web_login_valid_login_keeps_jwts_on_server_and_sets_host_cookie(harness: BffHarness) -> None:
    binder, csrf = harness.identity_challenge()
    completed = _login(harness, binder, csrf)
    secret = cookie_value(completed, "__Host-cmv_session")
    session = harness.call("GET", "/web/session", cookies=[f"__Host-cmv_session={secret}"])

    session_cookie = next(cookie for cookie in set_cookies(completed) if cookie.startswith("__Host-cmv_session="))
    exposed = json.dumps([completed, session]) + harness.log.getvalue()
    assert completed["statusCode"] == 204
    assert session["statusCode"] == 200
    assert secret != binder
    assert any(cookie.startswith("__Host-cmv_identity=;") for cookie in set_cookies(completed))
    assert {"Path=/", "HttpOnly", "Secure", "SameSite=Lax"} <= {part.strip() for part in session_cookie.split(";")}
    assert "Domain" not in session_cookie
    assert "jwt" not in exposed
    assert "refresh" not in exposed
    assert "synthetic-password" not in exposed


@pytest.mark.parametrize(
    ("invalid", "status", "problem"),
    [
        ("unknown_csrf", 403, "CSRF_REJECTED"),
        ("missing_binder", 403, "CSRF_REJECTED"),
        ("other_binder", 403, "CSRF_REJECTED"),
        ("expired_binder", 403, "CSRF_REJECTED"),
        ("invalid_id", 401, "LOGIN_REJECTED"),
        ("other_origin", 403, "ORIGIN_REJECTED"),
    ],
)
def test_web_login_invalid_binding_or_token_rejects_without_session(
    harness: BffHarness, invalid: str, status: int, problem: str
) -> None:
    binder, csrf = harness.identity_challenge()
    if invalid == "expired_binder":
        harness.clock.current += IDENTITY_CHALLENGE_SECONDS
    harness.verifier.rejected = invalid == "invalid_id"
    binder = {"missing_binder": "", "other_binder": harness.identity_challenge()[0]}.get(invalid, binder)

    rejected = _login(
        harness,
        binder,
        "k1.synthetic-mismatch" if invalid == "unknown_csrf" else csrf,
        "https://other.example" if invalid == "other_origin" else APP_ORIGIN,
    )

    assert rejected["statusCode"] == status
    assert json.loads(str(rejected["body"]))["code"] == problem
    assert not [cookie for cookie in set_cookies(rejected) if cookie.startswith("__Host-cmv_session=")]


@pytest.mark.parametrize(
    ("body", "unavailable", "code", "outcome"),
    [
        ("{}", False, "REQUEST_INVALID", "rejected"),
        (LOGIN_BODY, True, "IDENTITY_PROVIDER_UNAVAILABLE", "failed"),
    ],
)
def test_web_login_provider_failure_returns_problem_and_logs_outcome(
    harness: BffHarness, body: str, unavailable: bool, code: str, outcome: str
) -> None:
    binder, csrf = harness.identity_challenge()
    harness.identity.unavailable = unavailable
    rejected = _login(harness, binder, csrf, body=body)

    logged = json.loads(harness.log.getvalue().splitlines()[-1])
    assert json.loads(str(rejected["body"]))["code"] == code
    assert not [cookie for cookie in set_cookies(rejected) if cookie.startswith("__Host-cmv_session=")]
    assert (logged["outcome"], logged["errorCode"]) == (outcome, code)


def test_identity_bootstrap_direct_request_does_not_issue_challenge(harness: BffHarness) -> None:
    response = harness.call("GET", "/web/auth/bootstrap", headers={"cloudfront-viewer-address": "192.0.2.1:443"})

    assert response["statusCode"] == 403
    assert not set_cookies(response)
