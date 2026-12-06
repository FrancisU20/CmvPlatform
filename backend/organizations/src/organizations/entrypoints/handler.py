import os
from functools import cache
from typing import Final

from aws_lambda_powertools.utilities.typing import LambdaContext
from messaging.invocation_endpoint import InvocationEndpoint
from messaging.json_value import JsonValue
from messaging.outbox_relay import first_unsent
from observability.structured_logger import StructuredLogger

from organizations.entrypoints.composition import build_advance, build_sender, build_services
from organizations.entrypoints.enrollment_messages import EnrollmentMessages
from organizations.entrypoints.operation_dispatcher import OperationDispatcher
from organizations.entrypoints.organizations_settings import OrganizationsSettings

SERVICE_NAME: Final = "organizations"

type LambdaEvent = dict[str, JsonValue]
type LambdaResult = dict[str, JsonValue]


def _logger(settings: OrganizationsSettings) -> StructuredLogger:
    return StructuredLogger(SERVICE_NAME, settings.environment)


@cache
def _endpoint() -> InvocationEndpoint:
    settings = OrganizationsSettings.from_environment()
    return InvocationEndpoint(OperationDispatcher(build_services(settings)).dispatch, _logger(settings))


@cache
def _messages() -> EnrollmentMessages:
    settings = OrganizationsSettings.from_environment()
    return EnrollmentMessages(build_advance(settings, os.environ["PEOPLE_PROCESS_FUNCTION"]), _logger(settings))


def api_handler(event: LambdaEvent, context: LambdaContext) -> LambdaResult:
    return _endpoint().handle(event)


def process_handler(event: LambdaEvent, context: LambdaContext) -> LambdaResult:
    records = event.get("Records")
    return _messages().handle(
        [record for record in records if isinstance(record, dict)] if isinstance(records, list) else []
    )


def relay_handler(event: dict[str, list[dict[str, dict[str, object]]]], context: LambdaContext) -> LambdaResult:
    settings = OrganizationsSettings.from_environment()
    sender = build_sender(settings, os.environ["PROCESS_QUEUE_URL"])
    unsent = first_unsent(event.get("Records", []), sender.send)
    failures: list[JsonValue] = [] if unsent is None else [{"itemIdentifier": unsent}]
    return {"batchItemFailures": failures}
