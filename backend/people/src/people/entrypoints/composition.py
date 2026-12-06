import boto3

from people.adapters.dynamodb_person_repository import DynamoDbPersonRepository
from people.adapters.system_clock import SystemClock
from people.adapters.uuid_identifier_source import UuidIdentifierSource
from people.application.confirm_person_registration import ConfirmPersonRegistration
from people.application.register_in_tenant import RegisterInTenant
from people.application.resolve_person_for_account import ResolvePersonForAccount
from people.entrypoints.people_services import PeopleServices
from people.entrypoints.people_settings import PeopleSettings


def build_services(settings: PeopleSettings) -> PeopleServices:
    clock = SystemClock()
    people = DynamoDbPersonRepository(boto3.client("dynamodb", region_name=settings.region), settings.table_name, clock)
    return PeopleServices(
        resolve_person=ResolvePersonForAccount(people),
        register_in_tenant=RegisterInTenant(people, UuidIdentifierSource(), clock),
        confirm_registration=ConfirmPersonRegistration(people),
    )
