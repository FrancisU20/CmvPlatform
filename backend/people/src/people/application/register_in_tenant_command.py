from dataclasses import dataclass

from people.domain.person_name import PersonName


@dataclass(frozen=True)
class RegisterInTenantCommand:
    tenant_id: str
    account_id: str
    process_reference: str
    name: PersonName
