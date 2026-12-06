from enum import StrEnum


class PeopleOperation(StrEnum):
    RESOLVE_PERSON_FOR_ACCOUNT = "ResolvePersonForAccount"
    REGISTER_IN_TENANT = "RegisterInTenant"
    CONFIRM_PERSON_REGISTRATION = "ConfirmPersonRegistration"
