import json
import uuid

import pytest
from app_bff.domain.attempt_policy import ATTEMPTS_PER_WINDOW
from app_bff_doubles.bff_harness import ACCOUNT_ID, APP_ORIGIN, MOBILE_CLIENT_ID, BffHarness, HttpResult, header
from app_bff_doubles.module_world import ORGANIZATIONS_FUNCTION
from organizations.adapters.simulated.synthetic_tenants import SYNTHETIC_TENANTS

NORTH = SYNTHETIC_TENANTS[0][0].tenant_id
QUITO, IBARRA = (site.site_id for site in SYNTHETIC_TENANTS[0][1])
SOUTH = SYNTHETIC_TENANTS[1][0].tenant_id
CUENCA = SYNTHETIC_TENANTS[1][1][0].site_id
OTHER_ACCOUNT = "6f1b8d0e-0000-4000-8000-000000000032"


def _claims(harness: BffHarness, account_id: str = ACCOUNT_ID) -> dict[str, str]:
    now = harness.clock.now()
    return {
        "sub": account_id,
        "client_id": MOBILE_CLIENT_ID,
        "token_use": "access",
        "iat": str(now),
        "auth_time": str(now),
        "origin_jti": "synthetic-family",
        "scope": "cmv-api/mobile",
        "exp": str(now + 600),
    }


def _json(result: HttpResult) -> dict[str, object]:
    return dict(json.loads(str(result["body"])))


def _site_ids(body: dict[str, object]) -> list[object]:
    sites = body["sites"]
    return [site["siteId"] for site in sites if isinstance(site, dict)] if isinstance(sites, list) else []


def _web_enroll(harness: BffHarness, secret: str, tenant_id: str, site_id: str, **overrides: str) -> HttpResult:
    body = {"primarySiteId": site_id, "givenName": "Persona", "familyName": "Sintética"}
    headers = {
        "origin": APP_ORIGIN,
        "x-csrf-token": harness.csrf(secret),
        "idempotency-key": overrides.pop("key", str(uuid.uuid4())),
        **overrides,
    }
    return harness.call(
        "POST",
        f"/web/tenants/{tenant_id}/enrollments",
        cookies=[f"__Host-cmv_session={secret}"],
        headers=headers,
        body=json.dumps(body),
    )


def _web_get(harness: BffHarness, secret: str, path: str, query: dict[str, str] | None = None) -> HttpResult:
    return harness.call("GET", path, cookies=[f"__Host-cmv_session={secret}"], query=query or {})


def test_web_enrollment_creates_a_pending_membership_in_the_chosen_site(harness: BffHarness) -> None:
    secret = harness.login()

    options = _web_get(harness, secret, f"/web/tenants/{NORTH}/enrollment-options")
    started = _web_enroll(harness, secret, NORTH, IBARRA)
    harness.modules.drain_enrollments()
    enrollment = _web_get(harness, secret, f"/web/tenants/{NORTH}/enrollments/me")
    membership = _web_get(harness, secret, f"/web/tenants/{NORTH}/membership")

    assert _site_ids(_json(options)) == [QUITO, IBARRA]
    assert started["statusCode"] == 202
    assert _json(enrollment)["enrollmentStatus"] == "Completed"
    assert _json(membership) == {
        "tenantId": NORTH,
        "membershipStatus": "Pending",
        "activeSiteId": IBARRA,
        "primarySiteId": IBARRA,
    }


def test_mobile_enrollment_uses_the_bearer_account_without_csrf(harness: BffHarness) -> None:
    claims = _claims(harness)
    body = json.dumps({"primarySiteId": CUENCA, "givenName": "Persona", "familyName": "Sintética"})

    started = harness.call(
        "POST",
        f"/m/tenants/{SOUTH}/enrollments",
        claims=claims,
        headers={"idempotency-key": str(uuid.uuid4())},
        body=body,
    )
    harness.modules.drain_enrollments()

    assert started["statusCode"] == 202
    assert _json(harness.call("GET", f"/m/tenants/{SOUTH}/membership", claims=claims))["primarySiteId"] == CUENCA


def test_membership_tampered_tenant_site_or_account_never_widens_access(harness: BffHarness) -> None:
    secret = harness.login()
    _web_enroll(harness, secret, NORTH, QUITO)
    _web_enroll(harness, secret, SOUTH, CUENCA)
    harness.modules.drain_enrollments()
    other = _claims(harness, OTHER_ACCOUNT)
    unknown_tenant = str(uuid.uuid4())

    outcomes = {
        "own site": _web_get(harness, secret, f"/web/tenants/{NORTH}/membership", {"siteId": IBARRA}),
        "site of the other tenant": _web_get(harness, secret, f"/web/tenants/{NORTH}/membership", {"siteId": CUENCA}),
        "other tenant site swapped": _web_get(harness, secret, f"/web/tenants/{SOUTH}/membership", {"siteId": QUITO}),
        "unknown tenant": _web_get(harness, secret, f"/web/tenants/{unknown_tenant}/membership"),
        "other account": harness.call("GET", f"/m/tenants/{NORTH}/membership", claims=other),
        "malformed tenant": _web_get(harness, secret, "/web/tenants/not-a-tenant/membership"),
    }

    assert {name: result["statusCode"] for name, result in outcomes.items()} == {
        "own site": 200,
        "site of the other tenant": 404,
        "other tenant site swapped": 404,
        "unknown tenant": 404,
        "other account": 404,
        "malformed tenant": 400,
    }
    assert _json(outcomes["own site"])["activeSiteId"] == IBARRA
    assert _json(outcomes["unknown tenant"])["code"] == _json(outcomes["other account"])["code"] == "TENANT_NOT_FOUND"


@pytest.mark.parametrize(("method", "path"), [("GET", "/web/admin/tenants"), ("POST", "/m/admin/grants")])
def test_privileged_operation_with_a_normal_session_is_disabled(harness: BffHarness, method: str, path: str) -> None:
    secret = harness.login()

    result = harness.call(method, path, cookies=[f"__Host-cmv_session={secret}"], claims=_claims(harness))

    assert result["statusCode"] == 403
    assert _json(result)["code"] == "PRIVILEGED_OPERATIONS_DISABLED"


def test_start_enrollment_over_http_enforces_idempotency_key(harness: BffHarness) -> None:
    secret = harness.login()
    key = str(uuid.uuid4())

    missing = _web_enroll(harness, secret, NORTH, QUITO, **{"idempotency-key": ""})
    first = _web_enroll(harness, secret, NORTH, QUITO, key=key)
    replayed = _web_enroll(harness, secret, NORTH, QUITO, key=key)
    reused = _web_enroll(harness, secret, NORTH, IBARRA, key=key)

    assert _json(missing)["code"] == "IDEMPOTENCY_KEY_REQUIRED"
    assert (first["statusCode"], replayed["statusCode"]) == (202, 202)
    assert reused["statusCode"] == 409
    assert _json(reused)["code"] == "IDEMPOTENCY_KEY_REUSED"


def test_enrollment_operations_beyond_the_attempt_limit_return_429(harness: BffHarness) -> None:
    claims = _claims(harness)
    path = f"/m/tenants/{NORTH}/enrollment-options"

    statuses = [harness.call("GET", path, claims=claims)["statusCode"] for attempt in range(ATTEMPTS_PER_WINDOW + 1)]

    limited = harness.call("GET", path, claims=claims)
    assert statuses[-1] == 429
    assert int(header(limited, "Retry-After")) >= 1


def test_enrollment_options_with_organizations_unavailable_return_503(harness: BffHarness) -> None:
    harness.modules.lambdas.unavailable.add(ORGANIZATIONS_FUNCTION)

    result = harness.call("GET", f"/m/tenants/{NORTH}/enrollment-options", claims=_claims(harness))

    assert result["statusCode"] == 503
    assert _json(result)["code"] == "MODULE_UNAVAILABLE"
    assert header(result, "Retry-After") == "1"
