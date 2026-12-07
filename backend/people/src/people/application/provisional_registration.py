from dataclasses import dataclass

from people.domain.person import Person


@dataclass(frozen=True)
class ProvisionalRegistration:
    person: Person
    process_reference: str
    expires_at: int
    stale_person_id: str | None
