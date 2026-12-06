from dataclasses import dataclass
from typing import Final

from people.domain.people_error import PeopleError
from people.domain.people_problem import PeopleProblem
from people.domain.problem_kind import ProblemKind

MAX_NAME_LENGTH: Final = 80


def _valid(part: str) -> bool:
    return 0 < len(part) <= MAX_NAME_LENGTH and part == part.strip() and part.isprintable()


@dataclass(frozen=True)
class PersonName:
    given_name: str
    family_name: str

    def __post_init__(self) -> None:
        if not (_valid(self.given_name) and _valid(self.family_name)):
            raise PeopleError(PeopleProblem.REQUEST_INVALID, ProblemKind.VALIDATION)
