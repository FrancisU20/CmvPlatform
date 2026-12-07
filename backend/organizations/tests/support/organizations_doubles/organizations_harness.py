import io
import json
import uuid
from collections.abc import Mapping
from dataclasses import dataclass

from messaging.invocation_endpoint import InvocationEndpoint
from messaging.json_value import JsonValue
from mypy_boto3_dynamodb.client import DynamoDBClient
from observability.structured_logger import StructuredLogger
from organizations.adapters.dynamodb_enrollment_repository import DynamoDbEnrollmentRepository
from organizations.adapters.dynamodb_membership_directory import DynamoDbMembershipDirectory
from organizations.adapters.dynamodb_tenant_directory import DynamoDbTenantDirectory
from organizations.adapters.simulated.synthetic_tenants import SYNTHETIC_TENANTS
from organizations.application.advance_enrollment import AdvanceEnrollment
from organizations.application.get_enrollment_options import GetEnrollmentOptions
from organizations.application.get_my_enrollment import GetMyEnrollment
from organizations.application.provision_tenant import ProvisionTenant
from organizations.application.resolve_membership_context import ResolveMembershipContext
from organizations.application.start_enrollment import StartEnrollment
from organizations.domain.enrollment_policy import EnrollmentPolicy
from organizations.domain.tenant import Tenant
from organizations.domain.tenant_lifecycle import TenantLifecycle
from organizations.entrypoints.enrollment_messages import EnrollmentMessages
from organizations.entrypoints.operation_dispatcher import OperationDispatcher
from organizations.entrypoints.organizations_services import OrganizationsServices

from organizations_doubles.fake_people_registry import FakePeopleRegistry

TABLE_NAME = "cmv-test-organizations"
START_TIME = 1_900_000_000
ACCOUNT_ID = "6f1b8d0e-0000-4000-8000-000000000031"
NORTH = SYNTHETIC_TENANTS[0][0]
QUITO = SYNTHETIC_TENANTS[0][1][0]
IBARRA = SYNTHETIC_TENANTS[0][1][1]
SOUTH = SYNTHETIC_TENANTS[1][0]
CUENCA = SYNTHETIC_TENANTS[1][1][0]


@dataclass
class SettableClock:
    current: int

    def now(self) -> int:
        return self.current


@dataclass
class OrganizationsHarness:
    dynamodb: DynamoDBClient
    clock: SettableClock
    tenants: DynamoDbTenantDirectory
    enrollments: DynamoDbEnrollmentRepository
    people: FakePeopleRegistry
    endpoint: InvocationEndpoint
    messages: EnrollmentMessages
    logs: io.StringIO

    def invoke(self, operation: str, payload: dict[str, object], **options: object) -> dict[str, object]:
        message = {
            "version": 1,
            "operation": operation,
            "requestId": "synthetic-request-1",
            "traceparent": None,
            "context": {
                "accountId": options.get("account_id", ACCOUNT_ID),
                "tenantId": payload.get("tenantId"),
                "personId": None,
                "siteId": None,
                "grants": [],
            },
            "idempotency": options.get("idempotency"),
            "payload": payload,
        }
        wire: dict[str, JsonValue] = json.loads(json.dumps(message))
        return dict(self.endpoint.handle(wire))

    def start(self, key: str = "6f1b8d0e-0000-4000-8000-000000000071", **payload: object) -> dict[str, object]:
        fingerprint = str(payload.pop("fingerprint", "a" * 64))
        body = {
            "tenantId": NORTH.tenant_id,
            "primarySiteId": QUITO.site_id,
            "givenName": "Persona",
            "familyName": "Sintética",
            **payload,
        }
        return self.invoke("StartEnrollment", body, idempotency={"key": key, "fingerprint": fingerprint})

    def relay_pending(self) -> dict[str, object]:
        outbox = self.dynamodb.scan(
            TableName=TABLE_NAME,
            FilterExpression="begins_with(pk, :prefix)",
            ExpressionAttributeValues={":prefix": {"S": "OUTBOX#"}},
        )["Items"]
        records: list[Mapping[str, JsonValue]] = [
            {"messageId": str(uuid.uuid4()), "body": item["message"]["S"]} for item in outbox
        ]
        return dict(self.messages.handle(records))

    def change_tenant(self, lifecycle: TenantLifecycle, policy: EnrollmentPolicy) -> None:
        self.tenants.save(Tenant(NORTH.tenant_id, NORTH.display_name, lifecycle, policy), ())


def problem_code(result: dict[str, object]) -> object:
    problem = result["problem"]
    return problem["code"] if isinstance(problem, dict) else None


def body(result: dict[str, object]) -> dict[str, object]:
    found = result["body"]
    return dict(found) if isinstance(found, dict) else {}


def message_body(message: str) -> dict[str, object]:
    return dict(json.loads(message))


def build_organizations_harness(dynamodb: DynamoDBClient) -> OrganizationsHarness:
    clock = SettableClock(START_TIME)
    tenants = DynamoDbTenantDirectory(dynamodb, TABLE_NAME)
    enrollments = DynamoDbEnrollmentRepository(dynamodb, TABLE_NAME, clock)
    provision = ProvisionTenant(tenants)
    provision.execute(*SYNTHETIC_TENANTS[0])
    provision.execute(*SYNTHETIC_TENANTS[1])
    people = FakePeopleRegistry()
    services = OrganizationsServices(
        get_enrollment_options=GetEnrollmentOptions(tenants),
        start_enrollment=StartEnrollment(tenants, enrollments, clock),
        get_my_enrollment=GetMyEnrollment(enrollments),
        resolve_membership_context=ResolveMembershipContext(tenants, DynamoDbMembershipDirectory(dynamodb, TABLE_NAME)),
    )
    logs = io.StringIO()
    logger = StructuredLogger(f"organizations-test-{uuid.uuid4()}", "test", logs)
    return OrganizationsHarness(
        dynamodb=dynamodb,
        clock=clock,
        tenants=tenants,
        enrollments=enrollments,
        people=people,
        endpoint=InvocationEndpoint(OperationDispatcher(services).dispatch, logger),
        messages=EnrollmentMessages(AdvanceEnrollment(enrollments, people, clock), logger),
        logs=logs,
    )
