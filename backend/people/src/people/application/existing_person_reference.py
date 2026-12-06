from dataclasses import dataclass

from people.domain.person_name import PersonName


@dataclass(frozen=True)
class ExistingPersonReference:
    tenant_id: str
    account_id: str
    process_reference: str
    person_id: str
    expires_at: int
    renewed_name: PersonName | None
