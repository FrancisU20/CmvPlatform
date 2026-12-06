import io
import uuid
from dataclasses import dataclass
from typing import cast

from messaging.invocation_endpoint import InvocationEndpoint
from mypy_boto3_dynamodb.client import DynamoDBClient
from mypy_boto3_lambda.client import LambdaClient
from observability.structured_logger import StructuredLogger
from organizations.adapters.dynamodb_enrollment_repository import DynamoDbEnrollmentRepository
from organizations.adapters.dynamodb_membership_directory import DynamoDbMembershipDirectory
from organizations.adapters.dynamodb_tenant_directory import DynamoDbTenantDirectory
from organizations.adapters.lambda_people_registry import LambdaPeopleRegistry
from organizations.adapters.simulated.synthetic_tenants import SYNTHETIC_TENANTS
from organizations.application.advance_enrollment import AdvanceEnrollment
from organizations.application.get_enrollment_options import GetEnrollmentOptions
from organizations.application.get_my_enrollment import GetMyEnrollment
from organizations.application.provision_tenant import ProvisionTenant
from organizations.application.resolve_membership_context import ResolveMembershipContext
from organizations.application.start_enrollment import StartEnrollment
from organizations.entrypoints.enrollment_messages import EnrollmentMessages
from organizations.entrypoints.operation_dispatcher import OperationDispatcher as OrganizationsDispatcher
from organizations.entrypoints.organizations_services import OrganizationsServices
from people.adapters.dynamodb_person_repository import DynamoDbPersonRepository
from people.adapters.uuid_identifier_source import UuidIdentifierSource
from people.application.confirm_person_registration import ConfirmPersonRegistration
from people.application.register_in_tenant import RegisterInTenant
from people.application.resolve_person_for_account import ResolvePersonForAccount
from people.entrypoints.handler import API_OPERATIONS, PROCESS_OPERATIONS
from people.entrypoints.operation_dispatcher import OperationDispatcher as PeopleDispatcher
from people.entrypoints.people_services import PeopleServices

from app_bff_doubles.in_process_lambda import InProcessLambda
from app_bff_doubles.mutable_clock import MutableClock

ORGANIZATIONS_TABLE = "cmv-test-organizations"
PEOPLE_TABLE = "cmv-test-people"
ORGANIZATIONS_FUNCTION = "cmv-test-organizations"
PEOPLE_FUNCTION = "cmv-test-people"
PEOPLE_PROCESS_FUNCTION = "cmv-test-people-process"


def create_table(dynamodb: DynamoDBClient, table_name: str) -> None:
    dynamodb.create_table(
        TableName=table_name,
        KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
        AttributeDefinitions=[
            {"AttributeName": "pk", "AttributeType": "S"},
            {"AttributeName": "sk", "AttributeType": "S"},
        ],
        BillingMode="PAY_PER_REQUEST",
    )


@dataclass
class ModuleWorld:
    dynamodb: DynamoDBClient
    lambdas: InProcessLambda
    messages: EnrollmentMessages

    @property
    def client(self) -> LambdaClient:
        return cast("LambdaClient", self.lambdas)

    def drain_enrollments(self) -> None:
        outbox = self.dynamodb.scan(
            TableName=ORGANIZATIONS_TABLE,
            FilterExpression="begins_with(pk, :prefix)",
            ExpressionAttributeValues={":prefix": {"S": "OUTBOX#"}},
        )["Items"]
        self.messages.handle([{"messageId": str(uuid.uuid4()), "body": item["message"]["S"]} for item in outbox])


def build_module_world(dynamodb: DynamoDBClient, clock: MutableClock) -> ModuleWorld:
    create_table(dynamodb, ORGANIZATIONS_TABLE)
    create_table(dynamodb, PEOPLE_TABLE)
    logger = StructuredLogger(f"modules-{uuid.uuid4()}", "test", io.StringIO())
    lambdas = InProcessLambda()
    people = DynamoDbPersonRepository(dynamodb, PEOPLE_TABLE, clock)
    people_services = PeopleServices(
        resolve_person=ResolvePersonForAccount(people),
        register_in_tenant=RegisterInTenant(people, UuidIdentifierSource(), clock),
        confirm_registration=ConfirmPersonRegistration(people),
    )
    tenants = DynamoDbTenantDirectory(dynamodb, ORGANIZATIONS_TABLE)
    enrollments = DynamoDbEnrollmentRepository(dynamodb, ORGANIZATIONS_TABLE, clock)
    provision = ProvisionTenant(tenants)
    provision.execute(*SYNTHETIC_TENANTS[0])
    provision.execute(*SYNTHETIC_TENANTS[1])
    organizations = OrganizationsServices(
        get_enrollment_options=GetEnrollmentOptions(tenants),
        start_enrollment=StartEnrollment(tenants, enrollments, clock),
        get_my_enrollment=GetMyEnrollment(enrollments),
        resolve_membership_context=ResolveMembershipContext(
            tenants, DynamoDbMembershipDirectory(dynamodb, ORGANIZATIONS_TABLE)
        ),
    )
    lambdas.functions.update(
        {
            ORGANIZATIONS_FUNCTION: InvocationEndpoint(OrganizationsDispatcher(organizations).dispatch, logger).handle,
            PEOPLE_FUNCTION: InvocationEndpoint(
                PeopleDispatcher(people_services, API_OPERATIONS).dispatch, logger
            ).handle,
            PEOPLE_PROCESS_FUNCTION: InvocationEndpoint(
                PeopleDispatcher(people_services, PROCESS_OPERATIONS).dispatch, logger
            ).handle,
        }
    )
    registry = LambdaPeopleRegistry(cast("LambdaClient", lambdas), PEOPLE_PROCESS_FUNCTION)
    messages = EnrollmentMessages(AdvanceEnrollment(enrollments, registry, clock), logger)
    return ModuleWorld(dynamodb, lambdas, messages)
