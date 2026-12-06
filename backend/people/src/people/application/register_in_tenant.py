from typing import Final

from people.application.existing_person_reference import ExistingPersonReference
from people.application.ports.clock import Clock
from people.application.ports.identifier_source import IdentifierSource
from people.application.ports.person_repository import PersonRepository
from people.application.provisional_registration import ProvisionalRegistration
from people.application.register_in_tenant_command import RegisterInTenantCommand
from people.domain.people_error import PeopleError
from people.domain.people_problem import PeopleProblem
from people.domain.person import Person
from people.domain.problem_kind import ProblemKind
from people.domain.retention import PROVISIONAL_RETENTION_SECONDS

MAX_ATTEMPTS: Final = 2


class RegisterInTenant:
    def __init__(self, people: PersonRepository, identifiers: IdentifierSource, clock: Clock) -> None:
        self._people = people
        self._identifiers = identifiers
        self._clock = clock

    def execute(self, command: RegisterInTenantCommand) -> str:
        return self._attempt(command, MAX_ATTEMPTS)

    def _attempt(self, command: RegisterInTenantCommand, remaining: int) -> str:
        if remaining == 0:
            raise PeopleError(PeopleProblem.REGISTRATION_CONFLICT, ProblemKind.CONFLICT)
        known = self._people.find_by_process(command.tenant_id, command.process_reference)
        if known is not None:
            return known
        expires_at = self._clock.now() + PROVISIONAL_RETENTION_SECONDS
        link = self._people.find_link(command.tenant_id, command.account_id)
        if link is not None and link.person_exists:
            reused = self._people.reference_existing(
                ExistingPersonReference(
                    tenant_id=command.tenant_id,
                    account_id=command.account_id,
                    process_reference=command.process_reference,
                    person_id=link.person_id,
                    expires_at=expires_at,
                    renewed_name=None if link.confirmed else command.name,
                )
            )
            return reused or self._attempt(command, remaining - 1)
        registration = ProvisionalRegistration(
            person=Person(self._identifiers.new_identifier(), command.tenant_id, command.account_id, command.name),
            process_reference=command.process_reference,
            expires_at=expires_at,
            stale_person_id=link.person_id if link is not None else None,
        )
        if self._people.register(registration):
            return registration.person.person_id
        return self._attempt(command, remaining - 1)
