import json
from typing import TYPE_CHECKING, Final

from botocore.exceptions import BotoCoreError, ClientError
from messaging.invocation_context import InvocationContext
from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.json_value import JsonValue
from messaging.module_invocation import ModuleInvocation
from messaging.module_result import ModuleResult

from organizations.application.people_rejected_error import PeopleRejectedError
from organizations.application.people_unavailable_error import PeopleUnavailableError
from organizations.application.process_trace import ProcessTrace
from organizations.domain.enrollment import Enrollment

if TYPE_CHECKING:
    from mypy_boto3_lambda.client import LambdaClient

RETRYABLE_KINDS: Final = frozenset({"Unavailable", "Unexpected"})


def _context(enrollment: Enrollment) -> InvocationContext:
    return InvocationContext(
        account_id=enrollment.account_id, tenant_id=enrollment.tenant_id, person_id=None, site_id=None, grants=()
    )


def _person_id(result: ModuleResult) -> str:
    body = result.body or {}
    person_id = body.get("personId")
    if not isinstance(person_id, str):
        raise PeopleUnavailableError
    return person_id


class LambdaPeopleRegistry:
    def __init__(self, client: LambdaClient, function_name: str) -> None:
        self._client = client
        self._function = function_name

    def register(self, enrollment: Enrollment, trace: ProcessTrace) -> str:
        applicant = enrollment.applicant
        if applicant is None:
            raise PeopleRejectedError("APPLICANT_MISSING")
        return _person_id(
            self._invoke(
                "RegisterInTenant",
                enrollment,
                trace,
                {
                    "accountId": enrollment.account_id,
                    "tenantId": enrollment.tenant_id,
                    "processReference": enrollment.process_reference,
                    "givenName": applicant.given_name,
                    "familyName": applicant.family_name,
                },
            )
        )

    def confirm(self, enrollment: Enrollment, trace: ProcessTrace) -> None:
        self._invoke(
            "ConfirmPersonRegistration",
            enrollment,
            trace,
            {"tenantId": enrollment.tenant_id, "processReference": enrollment.process_reference},
        )

    def _invoke(
        self, operation: str, enrollment: Enrollment, trace: ProcessTrace, payload: dict[str, JsonValue]
    ) -> ModuleResult:
        invocation = ModuleInvocation(
            operation=operation,
            request_id=trace.request_id,
            traceparent=trace.traceparent,
            context=_context(enrollment),
            idempotency=None,
            payload=payload,
        )
        try:
            response = self._client.invoke(
                FunctionName=self._function, Payload=json.dumps(invocation.to_message()).encode("utf-8")
            )
            if response.get("FunctionError"):
                raise PeopleUnavailableError
            result = ModuleResult.read(json.loads(response["Payload"].read()))
        except (BotoCoreError, ClientError, InvocationRejectedError, ValueError) as error:
            raise PeopleUnavailableError from error
        problem = result.problem
        if problem is None:
            return result
        if problem.kind in RETRYABLE_KINDS:
            raise PeopleUnavailableError
        raise PeopleRejectedError(problem.code)
