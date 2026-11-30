import pytest
from app_bff.domain.access_catalog import required_context
from app_bff.domain.context_requirement import ContextRequirement


@pytest.mark.parametrize(
    ("operation", "requirement"),
    [
        ("RegisterInTenant", ContextRequirement.ACCOUNT_ONLY),
        ("AcceptInvitation", ContextRequirement.MEMBER),
        ("UnknownOperation", ContextRequirement.MEMBER),
    ],
)
def test_required_context_only_registration_is_account_only(operation: str, requirement: ContextRequirement) -> None:
    assert required_context(operation) is requirement
