from people.application.ports.person_repository import PersonRepository
from people.domain.people_error import PeopleError
from people.domain.people_problem import PeopleProblem
from people.domain.problem_kind import ProblemKind


class ConfirmPersonRegistration:
    def __init__(self, people: PersonRepository) -> None:
        self._people = people

    def execute(self, tenant_id: str, account_id: str, process_reference: str) -> str:
        person_id = self._people.find_by_process(tenant_id, process_reference)
        if person_id is None:
            raise PeopleError(PeopleProblem.REGISTRATION_NOT_FOUND, ProblemKind.NOT_FOUND)
        self._people.confirm(tenant_id, person_id, account_id)
        return person_id
