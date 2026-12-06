from dataclasses import dataclass
from typing import Final

from organizations.domain.organizations_error import OrganizationsError
from organizations.domain.organizations_problem import OrganizationsProblem
from organizations.domain.problem_kind import ProblemKind

MAX_NAME_LENGTH: Final = 80


def _valid(part: str) -> bool:
    return 0 < len(part) <= MAX_NAME_LENGTH and part == part.strip() and part.isprintable()


@dataclass(frozen=True)
class ApplicantName:
    given_name: str
    family_name: str

    def __post_init__(self) -> None:
        if not (_valid(self.given_name) and _valid(self.family_name)):
            raise OrganizationsError(OrganizationsProblem.REQUEST_INVALID, ProblemKind.VALIDATION)
