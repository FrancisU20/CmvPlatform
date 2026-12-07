from dataclasses import dataclass

from people.application.confirm_person_registration import ConfirmPersonRegistration
from people.application.register_in_tenant import RegisterInTenant
from people.application.resolve_person_for_account import ResolvePersonForAccount


@dataclass(frozen=True)
class PeopleServices:
    resolve_person: ResolvePersonForAccount
    register_in_tenant: RegisterInTenant
    confirm_registration: ConfirmPersonRegistration
