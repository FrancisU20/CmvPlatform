from typing import Protocol

from people.application.account_link import AccountLink
from people.application.existing_person_reference import ExistingPersonReference
from people.application.provisional_registration import ProvisionalRegistration


class PersonRepository(Protocol):
    def find_link(self, tenant_id: str, account_id: str) -> AccountLink | None: ...

    def find_by_process(self, tenant_id: str, process_reference: str) -> str | None: ...

    def register(self, registration: ProvisionalRegistration) -> bool: ...

    def reference_existing(self, reference: ExistingPersonReference) -> str | None: ...

    def confirm(self, tenant_id: str, person_id: str, account_id: str) -> None: ...
