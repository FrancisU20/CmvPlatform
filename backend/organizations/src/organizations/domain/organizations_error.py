from organizations.domain.organizations_problem import OrganizationsProblem
from organizations.domain.problem_kind import ProblemKind


class OrganizationsError(Exception):
    def __init__(self, problem: OrganizationsProblem, kind: ProblemKind) -> None:
        super().__init__(problem)
        self.problem = problem
        self.kind = kind


def tenant_not_found() -> OrganizationsError:
    return OrganizationsError(OrganizationsProblem.TENANT_NOT_FOUND, ProblemKind.NOT_FOUND)


def site_not_found() -> OrganizationsError:
    return OrganizationsError(OrganizationsProblem.SITE_NOT_FOUND, ProblemKind.NOT_FOUND)
