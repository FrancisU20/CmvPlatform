import pytest
from app_bff.application.idempotency_requirement import require_idempotency
from app_bff.domain.bff_error import BffError
from app_bff.domain.command_request import CommandRequest
from app_bff.domain.json_value import JsonValue

KEY = "6f1b8d0e-0000-4000-8000-000000000061"
ROUTE = "/web/invitations/{invitationId}/accept"


def _request(invitation_id: str, body: JsonValue) -> CommandRequest:
    return CommandRequest("POST", ROUTE, {"invitationId": invitation_id}, body)


def test_fingerprint_same_key_other_invitation_same_body_differs() -> None:
    first = require_idempotency(KEY, _request("invitation-a", {"accept": True}))
    second = require_idempotency(KEY, _request("invitation-b", {"accept": True}))

    assert first.fingerprint != second.fingerprint


def test_fingerprint_reordered_body_keys_is_stable() -> None:
    first = require_idempotency(KEY, _request("invitation-a", {"accept": True, "note": "ñ"}))
    second = require_idempotency(KEY, _request("invitation-a", {"note": "ñ", "accept": True}))

    assert first.fingerprint == second.fingerprint


@pytest.mark.parametrize(
    ("header", "body", "code"),
    [
        (None, {}, "IDEMPOTENCY_KEY_REQUIRED"),
        ("not-a-uuid", {}, "IDEMPOTENCY_KEY_INVALID"),
        (KEY, {"amount": 1.5}, "REQUEST_INVALID"),
    ],
)
def test_require_idempotency_invalid_input_rejects_with400_code(header: str | None, body: JsonValue, code: str) -> None:
    with pytest.raises(BffError) as raised:
        require_idempotency(header, _request("invitation-a", body))

    assert raised.value.code == code
