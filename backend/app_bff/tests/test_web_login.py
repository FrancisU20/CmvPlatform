import json
import urllib.parse

import pytest
from app_bff.domain.pkce import code_challenge
from app_bff_doubles.bff_harness import APP_ORIGIN, BffHarness, cookie_value, header, set_cookies


def _state_and_binder(harness: BffHarness) -> tuple[str, str, str]:
    started = harness.call("GET", "/auth/login")
    query = urllib.parse.parse_qs(urllib.parse.urlparse(header(started, "Location")).query)
    return query["state"][0], query["code_challenge"][0], cookie_value(started, "__Host-cmv_login")


def test_web_login_valid_login_keeps_jwts_on_server_and_sets_host_cookie(harness: BffHarness) -> None:
    state, challenge, binder = _state_and_binder(harness)

    completed = harness.call(
        "GET", "/auth/callback", query={"code": "code-1", "state": state}, cookies=[f"__Host-cmv_login={binder}"]
    )
    secret = cookie_value(completed, "__Host-cmv_session")
    session = harness.call("GET", "/web/session", cookies=[f"__Host-cmv_session={secret}"])

    session_cookie = next(cookie for cookie in set_cookies(completed) if cookie.startswith("__Host-cmv_session="))
    exposed = json.dumps([completed, session]) + harness.log.getvalue()
    assert completed["statusCode"] == 302
    assert session["statusCode"] == 200
    assert code_challenge(harness.identity.code_verifiers[0]) == challenge
    assert {"Path=/", "HttpOnly", "Secure", "SameSite=Lax"} <= {part.strip() for part in session_cookie.split(";")}
    assert "Domain" not in session_cookie
    assert "jwt" not in exposed
    assert "refresh" not in exposed


@pytest.mark.parametrize("attack", ["unknown_state", "missing_binder", "other_binder", "replayed_state", "bad_nonce"])
def test_web_login_tampered_callback_rejects_without_session(harness: BffHarness, attack: str) -> None:
    state, _, binder = _state_and_binder(harness)
    cookies = {
        "missing_binder": [],
        "other_binder": ["__Host-cmv_login=another-browser-binder-value"],
    }.get(attack, [f"__Host-cmv_login={binder}"])
    harness.verifier.tampered_nonce = attack == "bad_nonce"
    if attack == "replayed_state":
        harness.call("GET", "/auth/callback", query={"code": "code-1", "state": state}, cookies=cookies)
    callback_state = "x" * 43 if attack == "unknown_state" else state

    rejected = harness.call("GET", "/auth/callback", query={"code": "code-2", "state": callback_state}, cookies=cookies)

    assert rejected["statusCode"] == 302
    assert header(rejected, "Location") == f"{APP_ORIGIN}/?loginError=LOGIN_REJECTED"
    assert not [cookie for cookie in set_cookies(rejected) if cookie.startswith("__Host-cmv_session=")]


@pytest.mark.parametrize(
    ("query", "unavailable", "code", "outcome"),
    [
        ({"error": "access_denied"}, False, "REQUEST_INVALID", "rejected"),
        ({"code": "code-1"}, True, "IDENTITY_PROVIDER_UNAVAILABLE", "failed"),
    ],
)
def test_web_login_provider_failure_redirects_to_app_and_logs_outcome(
    harness: BffHarness, query: dict[str, str], unavailable: bool, code: str, outcome: str
) -> None:
    state, _, binder = _state_and_binder(harness)
    harness.identity.unavailable = unavailable

    redirected = harness.call(
        "GET", "/auth/callback", query=query | {"state": state}, cookies=[f"__Host-cmv_login={binder}"]
    )

    logged = json.loads(harness.log.getvalue().splitlines()[-1])
    assert header(redirected, "Location") == f"{APP_ORIGIN}/?loginError={code}"
    assert any(cookie.startswith("__Host-cmv_login=;") for cookie in set_cookies(redirected))
    assert (logged["outcome"], logged["errorCode"]) == (outcome, code)
