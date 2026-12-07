import json

import pytest
from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.entrypoints.problem_response import problem_response
from app_bff_doubles.bff_harness import APP_ORIGIN, EDGE_HEADERS, BffHarness


@pytest.mark.parametrize(
    ("kind", "status"),
    [
        (ErrorKind.VALIDATION, 400),
        (ErrorKind.UNAUTHENTICATED, 401),
        (ErrorKind.FORBIDDEN, 403),
        (ErrorKind.NOT_FOUND, 404),
        (ErrorKind.CONFLICT, 409),
        (ErrorKind.BUSINESS_RULE, 422),
        (ErrorKind.RATE_LIMITED, 429),
        (ErrorKind.UNEXPECTED, 500),
        (ErrorKind.UNAVAILABLE, 503),
    ],
)
def test_problem_response_each_kind_returns_problem_details(kind: ErrorKind, status: int) -> None:
    response = problem_response(BffError("SYNTHETIC_RULE", kind, 7), "synthetic-request")

    body = json.loads(str(response.body))
    assert response.status_code == status
    assert response.content_type == "application/problem+json"
    assert body == {
        "type": "urn:cmvplatform:problem:synthetic-rule",
        "title": body["title"],
        "status": status,
        "code": "SYNTHETIC_RULE",
        "requestId": "synthetic-request",
    }
    assert response.headers["Retry-After"] == "7"


@pytest.mark.parametrize(
    ("path", "status", "code", "operation"),
    [
        ("/web/unknown", 404, "ROUTE_NOT_FOUND", "GET UNMATCHED"),
        ("/web/session", 401, "SESSION_REQUIRED", "GET /web/session"),
    ],
)
def test_http_app_failures_return_problem_details_and_log_error_code(
    harness: BffHarness, path: str, status: int, code: str, operation: str
) -> None:
    result = harness.call("GET", path)

    logged = json.loads(harness.log.getvalue().splitlines()[-1])
    assert result["statusCode"] == status
    assert json.loads(str(result["body"]))["code"] == code
    assert (logged["errorCode"], logged["operation"]) == (code, operation)


def _broken_provider(email: str, password: str) -> str:
    raise RuntimeError(f"synthetic internal detail {email}{password}")


def test_http_app_unexpected_error_returns_generic_internal_error(
    harness: BffHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(harness.identity, "login", _broken_provider)
    binder, csrf = harness.identity_challenge()

    result = harness.call(
        "POST",
        "/web/auth/login",
        body=json.dumps({"email": "demo@cmvplatform.example", "password": "synthetic"}),
        headers=EDGE_HEADERS | {"origin": APP_ORIGIN, "x-csrf-token": csrf, "content-type": "application/json"},
        cookies=[f"__Host-cmv_identity={binder}"],
    )

    assert result["statusCode"] == 500
    assert json.loads(str(result["body"]))["code"] == "INTERNAL_ERROR"
    assert "synthetic internal detail" not in str(result["body"]) + harness.log.getvalue()


@pytest.mark.parametrize(
    ("traceparent", "expected"),
    [
        ("synthetic-secret", None),
        (
            "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01",
            "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01",
        ),
    ],
)
def test_request_middleware_logs_only_valid_traceparent(
    harness: BffHarness, traceparent: str, expected: str | None
) -> None:
    harness.call("GET", "/web/session", headers={"traceparent": traceparent})

    logged = json.loads(harness.log.getvalue().splitlines()[-1])
    assert logged.get("traceId") == expected
