from functools import cache
from typing import Final

from aws_lambda_powertools.utilities.typing import LambdaContext
from messaging.invocation_endpoint import InvocationEndpoint
from messaging.json_value import JsonValue
from observability.structured_logger import StructuredLogger

from people.entrypoints.composition import build_services
from people.entrypoints.operation_dispatcher import OperationDispatcher
from people.entrypoints.people_operation import PeopleOperation
from people.entrypoints.people_settings import PeopleSettings

SERVICE_NAME: Final = "people"
API_OPERATIONS: Final = frozenset({PeopleOperation.RESOLVE_PERSON_FOR_ACCOUNT})
PROCESS_OPERATIONS: Final = frozenset({PeopleOperation.REGISTER_IN_TENANT, PeopleOperation.CONFIRM_PERSON_REGISTRATION})

type InvocationMessage = dict[str, JsonValue]


@cache
def _handler(allowed: frozenset[PeopleOperation]) -> InvocationEndpoint:
    settings = PeopleSettings.from_environment()
    dispatcher = OperationDispatcher(build_services(settings), allowed)
    return InvocationEndpoint(dispatcher.dispatch, StructuredLogger(SERVICE_NAME, settings.environment))


def api_handler(event: InvocationMessage, context: LambdaContext) -> InvocationMessage:
    return _handler(API_OPERATIONS).handle(event)


def process_handler(event: InvocationMessage, context: LambdaContext) -> InvocationMessage:
    return _handler(PROCESS_OPERATIONS).handle(event)
