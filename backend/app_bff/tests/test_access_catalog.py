import pytest
from app_bff.domain.access_catalog import required_context
from app_bff.domain.context_requirement import ContextRequirement


@pytest.mark.parametrize(
    ("operation", "requirement"),
    [
        ("GetEnrollmentOptions", ContextRequirement.ACCOUNT_ONLY),
        ("StartEnrollment", ContextRequirement.ACCOUNT_ONLY),
        ("GetMyEnrollment", ContextRequirement.ACCOUNT_ONLY),
        ("RegisterInTenant", ContextRequirement.MEMBER),
        ("AcceptInvitation", ContextRequirement.MEMBER),
        ("UnknownOperation", ContextRequirement.MEMBER),
    ],
)
def test_required_context_enrollment_operations_are_account_only(
    operation: str, requirement: ContextRequirement
) -> None:
    assert required_context(operation) is requirement
