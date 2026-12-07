import json

import pytest
from app_bff_doubles.bff_harness import ACCOUNT_ID, MOBILE_CLIENT_ID, BffHarness

HEADERS = {"content-type": "application/json"}
VALID_NEW_PASSWORD = "Synthetic123"


@pytest.mark.parametrize("operation", ["register", "resend", "forgot-password"])
def test_identity_delivery_rejected_account_has_same_public_response(harness: BffHarness, operation: str) -> None:
    accepted: dict[str, str | bool] = {"email": "demo@cmvplatform.example"}
    rejected: dict[str, str | bool] = {"email": "rejected@cmvplatform.example"}
    if operation == "register":
        fields: dict[str, str | bool] = {"ageConfirmed": True, "password": VALID_NEW_PASSWORD}
        accepted |= fields
        rejected |= fields

    success = harness.call("POST", f"/m/auth/{operation}", headers=HEADERS, body=json.dumps(accepted))
    failure = harness.call("POST", f"/m/auth/{operation}", headers=HEADERS, body=json.dumps(rejected))

    assert success["statusCode"] == 204
    assert failure == success


def _claims(harness: BffHarness, family: str) -> dict[str, str]:
    now = harness.clock.now()
    return {
        "sub": ACCOUNT_ID,
        "client_id": MOBILE_CLIENT_ID,
        "token_use": "access",
        "iat": str(now),
        "auth_time": str(now),
        "exp": str(now + 600),
        "origin_jti": family,
        "scope": "cmv-api/mobile",
    }


def test_mobile_logout_revokes_current_family_and_preserves_other_device(harness: BffHarness) -> None:
    logged_in = harness.call(
        "POST",
        "/m/auth/login",
        headers=HEADERS,
        body=json.dumps({"email": "demo@cmvplatform.example", "password": "device"}),
    )
    issued = json.loads(str(logged_in["body"]))
    credential = json.dumps({"refreshToken": issued["refreshToken"]})
    assert logged_in["statusCode"] == 200
    assert "synthetic-device-refresh" not in issued["refreshToken"]

    ended = harness.call("POST", "/m/auth/logout", headers=HEADERS, body=credential)

    assert ended["statusCode"] == 204
    assert harness.call("GET", "/m/session", claims=_claims(harness, "device"))["statusCode"] == 401
    assert harness.call("GET", "/m/session", claims=_claims(harness, "other-device"))["statusCode"] == 200
    assert harness.call("POST", "/m/auth/refresh", headers=HEADERS, body=credential)["statusCode"] == 401


def test_identity_delivery_counts_canonical_email_across_origins(harness: BffHarness) -> None:
    addresses = [f"192.0.2.{index}" for index in range(1, 7)]
    attempts = [
        harness.call(
            "POST",
            "/m/auth/resend",
            headers=HEADERS,
            source_ip=address,
            body=json.dumps({"email": " DEMO@CMVPLATFORM.EXAMPLE " if index % 2 else "demo@cmvplatform.example"}),
        )["statusCode"]
        for index, address in enumerate(addresses)
    ]

    assert attempts == [204, 204, 204, 204, 204, 429]


@pytest.mark.parametrize(
    ("operation", "fields"),
    [("confirm", {"code": "123456"}), ("reset-password", {"code": "123456", "password": VALID_NEW_PASSWORD})],
)
def test_identity_code_operation_reports_neutral_problem_when_rejected(
    harness: BffHarness, operation: str, fields: dict[str, str]
) -> None:
    response = harness.call(
        "POST",
        f"/m/auth/{operation}",
        headers=HEADERS,
        body=json.dumps({"email": "rejected@cmvplatform.example", **fields}),
    )

    assert response["statusCode"] == 401
    assert json.loads(str(response["body"]))["code"] == "LOGIN_REJECTED"


@pytest.mark.parametrize(
    ("operation", "password", "fields"),
    [
        ("register", "alllowercase1", {"ageConfirmed": True}),
        ("reset-password", "NoDigitInPassword", {"code": "123456"}),
        ("register", "A1" + "🥾" * 5, {"ageConfirmed": True}),
        ("reset-password", "A1" + "x" * 255, {"code": "123456"}),
        ("register", " " + VALID_NEW_PASSWORD, {"ageConfirmed": True}),
        ("reset-password", VALID_NEW_PASSWORD + " ", {"code": "123456"}),
    ],
)
def test_identity_weak_new_password_is_rejected_before_provider(
    harness: BffHarness, operation: str, password: str, fields: dict[str, str | bool]
) -> None:
    harness.identity.unavailable = True
    rejected = harness.call(
        "POST",
        f"/m/auth/{operation}",
        headers=HEADERS,
        body=json.dumps({"email": "demo@cmvplatform.example", "password": password, **fields}),
    )

    assert rejected["statusCode"] == 400
    assert json.loads(str(rejected["body"]))["code"] == "REQUEST_INVALID"
    assert password not in str(rejected["body"]) + harness.log.getvalue()


@pytest.mark.parametrize("age_fields", [{}, {"ageConfirmed": False}, {"ageConfirmed": 1}])
def test_identity_register_requires_explicit_boolean_age_confirmation(
    harness: BffHarness, age_fields: dict[str, bool | int]
) -> None:
    harness.identity.unavailable = True
    rejected = harness.call(
        "POST",
        "/m/auth/register",
        headers=HEADERS,
        body=json.dumps({"email": "demo@cmvplatform.example", "password": VALID_NEW_PASSWORD, **age_fields}),
    )

    assert rejected["statusCode"] == 400
    assert json.loads(str(rejected["body"]))["code"] == "REQUEST_INVALID"
