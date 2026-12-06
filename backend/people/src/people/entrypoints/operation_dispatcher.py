from collections.abc import Callable, Mapping

from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.json_value import JsonValue
from messaging.message_fields import identifier, text
from messaging.module_invocation import ModuleInvocation
from messaging.module_result import ModuleResult

from people.application.register_in_tenant_command import RegisterInTenantCommand
from people.domain.people_error import PeopleError
from people.domain.people_problem import PeopleProblem
from people.domain.person_name import PersonName
from people.domain.problem_kind import ProblemKind
from people.entrypoints.people_operation import PeopleOperation
from people.entrypoints.people_services import PeopleServices

type OperationHandler = Callable[[ModuleInvocation], ModuleResult]


def _same_account(invocation: ModuleInvocation) -> str:
    account_id = identifier(invocation.payload, "accountId")
    if account_id != invocation.context.account_id:
        raise PeopleError(PeopleProblem.ACCOUNT_MISMATCH, ProblemKind.FORBIDDEN)
    return account_id


def _person_body(person_id: str | None) -> Mapping[str, JsonValue]:
    return {"personId": person_id}


class OperationDispatcher:
    def __init__(self, services: PeopleServices, allowed: frozenset[PeopleOperation]) -> None:
        self._services = services
        handlers: Mapping[PeopleOperation, OperationHandler] = {
            PeopleOperation.RESOLVE_PERSON_FOR_ACCOUNT: self._resolve_person,
            PeopleOperation.REGISTER_IN_TENANT: self._register_in_tenant,
            PeopleOperation.CONFIRM_PERSON_REGISTRATION: self._confirm_registration,
        }
        self._handlers: Mapping[str, OperationHandler] = {
            operation.value: handler for operation, handler in handlers.items() if operation in allowed
        }

    def dispatch(self, invocation: ModuleInvocation) -> ModuleResult:
        handler = self._handlers.get(invocation.operation)
        if handler is None:
            return ModuleResult.failed(PeopleProblem.OPERATION_UNKNOWN, ProblemKind.VALIDATION)
        try:
            return handler(invocation)
        except InvocationRejectedError:
            return ModuleResult.failed(PeopleProblem.REQUEST_INVALID, ProblemKind.VALIDATION)
        except PeopleError as error:
            return ModuleResult.failed(error.problem, error.kind)

    def _resolve_person(self, invocation: ModuleInvocation) -> ModuleResult:
        account_id = _same_account(invocation)
        tenant_id = identifier(invocation.payload, "tenantId")
        return ModuleResult.succeeded(_person_body(self._services.resolve_person.execute(tenant_id, account_id)))

    def _register_in_tenant(self, invocation: ModuleInvocation) -> ModuleResult:
        payload = invocation.payload
        command = RegisterInTenantCommand(
            tenant_id=identifier(payload, "tenantId"),
            account_id=_same_account(invocation),
            process_reference=identifier(payload, "processReference"),
            name=PersonName(text(payload, "givenName"), text(payload, "familyName")),
        )
        return ModuleResult.succeeded(_person_body(self._services.register_in_tenant.execute(command)))

    def _confirm_registration(self, invocation: ModuleInvocation) -> ModuleResult:
        payload = invocation.payload
        person_id = self._services.confirm_registration.execute(
            identifier(payload, "tenantId"), invocation.context.account_id, identifier(payload, "processReference")
        )
        return ModuleResult.succeeded(_person_body(person_id))
