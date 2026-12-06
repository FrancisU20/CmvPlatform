import io
import json
from dataclasses import dataclass

from messaging.invocation_endpoint import InvocationEndpoint
from messaging.json_value import JsonValue
from mypy_boto3_dynamodb.client import DynamoDBClient
from observability.structured_logger import StructuredLogger
from people.adapters.dynamodb_person_repository import DynamoDbPersonRepository
from people.adapters.uuid_identifier_source import UuidIdentifierSource
from people.application.confirm_person_registration import ConfirmPersonRegistration
from people.application.register_in_tenant import RegisterInTenant
from people.application.resolve_person_for_account import ResolvePersonForAccount
from people.entrypoints.handler import API_OPERATIONS, PROCESS_OPERATIONS
from people.entrypoints.operation_dispatcher import OperationDispatcher
from people.entrypoints.people_services import PeopleServices

TABLE_NAME = "cmv-test-people"
START_TIME = 1_900_000_000
TENANT_ID = "6f1b8d0e-0000-4000-8000-000000000001"
ACCOUNT_ID = "6f1b8d0e-0000-4000-8000-000000000031"


@dataclass
class SettableClock:
    current: int

    def now(self) -> int:
        return self.current


@dataclass
class PeopleHarness:
    dynamodb: DynamoDBClient
    clock: SettableClock
    api: InvocationEndpoint
    process: InvocationEndpoint

    def invoke(self, handler: InvocationEndpoint, operation: str, payload: dict[str, object]) -> dict[str, object]:
        message = {
            "version": 1,
            "operation": operation,
            "requestId": "synthetic-request-1",
            "traceparent": None,
            "context": {"accountId": ACCOUNT_ID, "tenantId": TENANT_ID, "personId": None, "siteId": None, "grants": []},
            "idempotency": None,
            "payload": payload,
        }
        wire: dict[str, JsonValue] = json.loads(json.dumps(message))
        return dict(handler.handle(wire))


def build_people_harness(dynamodb: DynamoDBClient) -> PeopleHarness:
    clock = SettableClock(START_TIME)
    repository = DynamoDbPersonRepository(dynamodb, TABLE_NAME, clock)
    services = PeopleServices(
        resolve_person=ResolvePersonForAccount(repository),
        register_in_tenant=RegisterInTenant(repository, UuidIdentifierSource(), clock),
        confirm_registration=ConfirmPersonRegistration(repository),
    )
    logger = StructuredLogger("people-test", "test", io.StringIO())
    return PeopleHarness(
        dynamodb,
        clock,
        InvocationEndpoint(OperationDispatcher(services, API_OPERATIONS).dispatch, logger),
        InvocationEndpoint(OperationDispatcher(services, PROCESS_OPERATIONS).dispatch, logger),
    )
