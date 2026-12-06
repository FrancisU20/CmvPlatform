from pathlib import Path, PurePosixPath

import pytest
from repo_tools.affected_modules import affected_modules
from repo_tools.module_catalog import ModuleCatalog

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
CATALOG = ModuleCatalog.discover(REPOSITORY_ROOT)


@pytest.mark.parametrize(
    ("changed_path", "expected"),
    [
        ("backend/households/src/households/domain/__init__.py", {"households"}),
        (
            "backend/people/contracts/operations/get-eligibility.v1.schema.json",
            {"people", "app_bff", "organizations", "households"},
        ),
        (
            "backend/notifications/email/contracts/email-request.v1.schema.json",
            {"email_notifications", "app_bff", "people", "households"},
        ),
        (
            "backend/messaging/src/messaging/event_envelope.py",
            {"messaging", "app_bff", "organizations", "people", "households", "document_verification"},
        ),
        (
            "backend/app_bff/contracts/module-invocation.v1.schema.json",
            {"app_bff", "organizations", "people", "households", "document_verification", "email_notifications"},
        ),
        ("pyproject.toml", CATALOG.names()),
    ],
)
def test_affected_modules_changed_path_selects_owner_and_contract_consumers(
    changed_path: str, expected: set[str]
) -> None:
    assert affected_modules(CATALOG, [PurePosixPath(changed_path)]) == expected
