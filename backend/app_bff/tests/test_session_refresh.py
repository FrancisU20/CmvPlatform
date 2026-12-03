import json
from dataclasses import replace

import pytest
from app_bff.domain.secret_digest import secret_digest
from app_bff_doubles.bff_harness import BffHarness, header


def test_authenticate_concurrent_refresh_calls_identity_provider_once(harness: BffHarness) -> None:
    secret = harness.login()
    harness.clock.current += 500
    concurrent_results = []
    harness.identity.on_refresh = lambda: concurrent_results.append(harness.authenticator.authenticate(secret))

    refreshed = harness.authenticator.authenticate(secret)

    stored = harness.sessions.find(secret_digest(secret))
    assert harness.identity.refresh_calls == 1
    assert concurrent_results[0].version == 1
    assert refreshed.version == 2
    assert stored is not None
    assert stored.version == 2
    assert harness.authenticator.tokens(stored).refresh_token == "synthetic-code-1-refresh-renewed-refresh"


@pytest.mark.parametrize(
    ("concurrent_holder", "unavailable", "code"),
    [(True, False, "SESSION_REFRESH_IN_PROGRESS"), (False, True, "IDENTITY_PROVIDER_UNAVAILABLE")],
)
def test_web_session_expired_access_without_refresh_returns_503_with_retry_after(
    harness: BffHarness, concurrent_holder: bool, unavailable: bool, code: str
) -> None:
    secret = harness.login()
    cookies = [f"__Host-cmv_session={secret}"]
    harness.clock.current += 700
    harness.identity.unavailable = unavailable
    concurrent = []
    harness.identity.on_refresh = lambda: concurrent.append(harness.call("GET", "/web/session", cookies=cookies))

    result = harness.call("GET", "/web/session", cookies=cookies)

    rejected = concurrent[0] if concurrent_holder else result
    assert rejected["statusCode"] == 503
    assert json.loads(str(rejected["body"]))["code"] == code
    assert header(rejected, "Retry-After") == "1"


def test_web_session_unreadable_sealed_tokens_returns_401_and_drops_session(harness: BffHarness) -> None:
    secret = harness.login()
    harness.clock.current += 500
    stored = harness.sessions.find(secret_digest(secret))
    assert stored is not None
    harness.sessions.delete(stored.session_hash)
    harness.sessions.create(replace(stored, sealed_tokens=replace(stored.sealed_tokens, key_id="retired")))

    result = harness.call("GET", "/web/session", cookies=[f"__Host-cmv_session={secret}"])

    assert result["statusCode"] == 401
    assert harness.sessions.find(stored.session_hash) is None
