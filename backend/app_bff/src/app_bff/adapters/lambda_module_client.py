import json
from collections.abc import Mapping
from typing import TYPE_CHECKING, Final

from botocore.exceptions import BotoCoreError, ClientError
from messaging.invocation_context import InvocationContext
from messaging.invocation_grant import InvocationGrant
from messaging.invocation_idempotency import InvocationIdempotency
from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.module_invocation import ModuleInvocation
from messaging.module_result import ModuleResult
from messaging.result_outcome import ResultOutcome

from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.module_call import ModuleCall
from app_bff.domain.module_name import ModuleName
from app_bff.domain.module_reply import ModuleReply
from app_bff.domain.problem_code import ProblemCode
from app_bff.domain.request_context import RequestContext

if TYPE_CHECKING:
    from mypy_boto3_lambda.client import LambdaClient

MODULE_RETRY_AFTER_SECONDS: Final = 1


def _unavailable() -> BffError:
    return BffError(ProblemCode.MODULE_UNAVAILABLE, ErrorKind.UNAVAILABLE, MODULE_RETRY_AFTER_SECONDS)


def _context(context: RequestContext) -> InvocationContext:
    return InvocationContext(
        account_id=context.account_id,
        tenant_id=context.tenant_id,
        person_id=context.person_id,
        site_id=context.site_id,
        grants=tuple(InvocationGrant.read(grant) for grant in context.grants),
    )


def _invocation(call: ModuleCall) -> ModuleInvocation:
    idempotency = call.idempotency
    return ModuleInvocation(
        operation=call.operation,
        request_id=call.trace.request_id,
        traceparent=call.trace.traceparent,
        context=_context(call.context),
        idempotency=None if idempotency is None else InvocationIdempotency(idempotency.key, idempotency.fingerprint),
        payload=call.payload,
    )


def _error_kind(kind: str) -> ErrorKind:
    try:
        return ErrorKind(kind)
    except ValueError:
        return ErrorKind.UNEXPECTED


class LambdaModuleClient:
    def __init__(self, client: LambdaClient, functions: Mapping[ModuleName, str]) -> None:
        self._client = client
        self._functions = functions

    def call(self, module: ModuleName, call: ModuleCall) -> ModuleReply:
        try:
            response = self._client.invoke(
                FunctionName=self._functions[module],
                Payload=json.dumps(_invocation(call).to_message()).encode("utf-8"),
            )
            if response.get("FunctionError"):
                raise _unavailable()
            result = ModuleResult.read(json.loads(response["Payload"].read()))
        except (BotoCoreError, ClientError, InvocationRejectedError, ValueError) as error:
            raise _unavailable() from error
        problem = result.problem
        if problem is not None:
            kind = _error_kind(problem.kind)
            if kind in {ErrorKind.UNAVAILABLE, ErrorKind.UNEXPECTED}:
                raise _unavailable()
            raise BffError(problem.code, kind)
        return ModuleReply(accepted=result.outcome is ResultOutcome.ACCEPTED, body=result.body or {})
