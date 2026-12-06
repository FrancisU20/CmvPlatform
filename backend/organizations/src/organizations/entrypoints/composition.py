import boto3

from organizations.adapters.dynamodb_enrollment_repository import DynamoDbEnrollmentRepository
from organizations.adapters.dynamodb_membership_directory import DynamoDbMembershipDirectory
from organizations.adapters.dynamodb_tenant_directory import DynamoDbTenantDirectory
from organizations.adapters.lambda_people_registry import LambdaPeopleRegistry
from organizations.adapters.sqs_outbox_sender import SqsOutboxSender
from organizations.adapters.system_clock import SystemClock
from organizations.application.advance_enrollment import AdvanceEnrollment
from organizations.application.get_enrollment_options import GetEnrollmentOptions
from organizations.application.get_my_enrollment import GetMyEnrollment
from organizations.application.resolve_membership_context import ResolveMembershipContext
from organizations.application.start_enrollment import StartEnrollment
from organizations.entrypoints.organizations_services import OrganizationsServices
from organizations.entrypoints.organizations_settings import OrganizationsSettings
from organizations.entrypoints.relay_settings import RelaySettings


def build_services(settings: OrganizationsSettings) -> OrganizationsServices:
    dynamodb = boto3.client("dynamodb", region_name=settings.region)
    tenants = DynamoDbTenantDirectory(dynamodb, settings.table_name)
    clock = SystemClock()
    enrollments = DynamoDbEnrollmentRepository(dynamodb, settings.table_name, clock)
    return OrganizationsServices(
        get_enrollment_options=GetEnrollmentOptions(tenants),
        start_enrollment=StartEnrollment(tenants, enrollments, clock),
        get_my_enrollment=GetMyEnrollment(enrollments),
        resolve_membership_context=ResolveMembershipContext(
            tenants, DynamoDbMembershipDirectory(dynamodb, settings.table_name)
        ),
    )


def build_advance(settings: OrganizationsSettings, people_function: str) -> AdvanceEnrollment:
    clock = SystemClock()
    enrollments = DynamoDbEnrollmentRepository(
        boto3.client("dynamodb", region_name=settings.region), settings.table_name, clock
    )
    people = LambdaPeopleRegistry(boto3.client("lambda", region_name=settings.region), people_function)
    return AdvanceEnrollment(enrollments, people, clock)


def build_sender(settings: RelaySettings) -> SqsOutboxSender:
    return SqsOutboxSender(boto3.client("sqs", region_name=settings.region), settings.queue_url)
