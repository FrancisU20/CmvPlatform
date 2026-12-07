from dataclasses import dataclass

from people.domain.person_name import PersonName


@dataclass(frozen=True)
class Person:
    person_id: str
    tenant_id: str
    account_id: str
    name: PersonName
