from app_bff.domain.secret_digest import secret_digest
from app_bff_doubles.bff_harness import BffHarness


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
