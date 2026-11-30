import json

import pytest
from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.entrypoints.problem_response import problem_response
from app_bff_doubles.bff_harness import BffHarness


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
    ("method", "path", "status", "code"),
    [
        ("GET", "/web/unknown", 404, "ROUTE_NOT_FOUND"),
        ("GET", "/auth/callback", 400, "REQUEST_INVALID"),
        ("GET", "/web/session", 401, "SESSION_REQUIRED"),
    ],
)
def test_http_app_failures_return_problem_details_and_log_error_code(
    harness: BffHarness, method: str, path: str, status: int, code: str
) -> None:
    result = harness.call(method, path)

    assert result["statusCode"] == status
    assert json.loads(str(result["body"]))["code"] == code
    assert json.loads(harness.log.getvalue().splitlines()[-1])["errorCode"] == code


def _broken_provider(state: str, nonce: str, code_challenge: str) -> str:
    raise RuntimeError(f"synthetic internal detail {state}{nonce}{code_challenge}")


def test_http_app_unexpected_error_returns_generic_internal_error(
    harness: BffHarness, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(harness.identity, "authorization_url", _broken_provider)

    result = harness.call("GET", "/auth/login")

    assert result["statusCode"] == 500
    assert json.loads(str(result["body"]))["code"] == "INTERNAL_ERROR"
    assert "synthetic internal detail" not in str(result["body"]) + harness.log.getvalue()
