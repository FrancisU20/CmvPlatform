from people.domain.people_problem import PeopleProblem
from people.domain.problem_kind import ProblemKind


class PeopleError(Exception):
    def __init__(self, problem: PeopleProblem, kind: ProblemKind) -> None:
        super().__init__(problem)
        self.problem = problem
        self.kind = kind
