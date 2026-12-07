from organizations.application.enrollment_view import EnrollmentView
from organizations.application.ports.enrollment_repository import EnrollmentRepository
from organizations.domain.organizations_error import OrganizationsError
from organizations.domain.organizations_problem import OrganizationsProblem
from organizations.domain.problem_kind import ProblemKind


class GetMyEnrollment:
    def __init__(self, enrollments: EnrollmentRepository) -> None:
        self._enrollments = enrollments

    def execute(self, tenant_id: str, account_id: str) -> EnrollmentView:
        enrollment = self._enrollments.find(tenant_id, account_id)
        if enrollment is None:
            raise OrganizationsError(OrganizationsProblem.ENROLLMENT_NOT_FOUND, ProblemKind.NOT_FOUND)
        return EnrollmentView.of(enrollment)
