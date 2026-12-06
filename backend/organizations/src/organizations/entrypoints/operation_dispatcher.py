from collections.abc import Callable, Mapping

from messaging.message_fields import identifier, optional_identifier, text
from messaging.module_invocation import ModuleInvocation
from messaging.module_result import ModuleResult

from organizations.application.membership_query import MembershipQuery
from organizations.application.process_trace import ProcessTrace
from organizations.application.start_enrollment_command import StartEnrollmentCommand
from organizations.domain.applicant_name import ApplicantName
from organizations.domain.organizations_error import OrganizationsError
from organizations.domain.organizations_problem import OrganizationsProblem
from organizations.domain.problem_kind import ProblemKind
from organizations.entrypoints.organizations_operation import OrganizationsOperation
from organizations.entrypoints.organizations_services import OrganizationsServices
from organizations.entrypoints.result_bodies import enrollment_body, membership_body, options_body

type OperationHandler = Callable[[ModuleInvocation], ModuleResult]


def _tenant(invocation: ModuleInvocation) -> str:
    tenant_id = identifier(invocation.payload, "tenantId")
    if invocation.context.tenant_id not in {None, tenant_id}:
        raise OrganizationsError(OrganizationsProblem.REQUEST_INVALID, ProblemKind.VALIDATION)
    return tenant_id


class OperationDispatcher:
    def __init__(self, services: OrganizationsServices) -> None:
        self._services = services
        self._handlers: Mapping[str, OperationHandler] = {
            OrganizationsOperation.GET_ENROLLMENT_OPTIONS: self._get_enrollment_options,
            OrganizationsOperation.START_ENROLLMENT: self._start_enrollment,
            OrganizationsOperation.GET_MY_ENROLLMENT: self._get_my_enrollment,
            OrganizationsOperation.RESOLVE_MEMBERSHIP_CONTEXT: self._resolve_membership_context,
        }

    def dispatch(self, invocation: ModuleInvocation) -> ModuleResult:
        handler = self._handlers.get(invocation.operation)
        if handler is None:
            return ModuleResult.failed(OrganizationsProblem.OPERATION_UNKNOWN, ProblemKind.VALIDATION)
        try:
            return handler(invocation)
        except OrganizationsError as error:
            return ModuleResult.failed(error.problem, error.kind)

    def _get_enrollment_options(self, invocation: ModuleInvocation) -> ModuleResult:
        options = self._services.get_enrollment_options.execute(_tenant(invocation))
        return ModuleResult.succeeded(options_body(options))

    def _start_enrollment(self, invocation: ModuleInvocation) -> ModuleResult:
        idempotency = invocation.idempotency
        if idempotency is None:
            raise OrganizationsError(OrganizationsProblem.IDEMPOTENCY_KEY_REQUIRED, ProblemKind.VALIDATION)
        payload = invocation.payload
        reply = self._services.start_enrollment.execute(
            StartEnrollmentCommand(
                tenant_id=_tenant(invocation),
                account_id=invocation.context.account_id,
                primary_site_id=identifier(payload, "primarySiteId"),
                applicant=ApplicantName(text(payload, "givenName"), text(payload, "familyName")),
                idempotency_key=idempotency.key,
                fingerprint=idempotency.fingerprint,
                trace=ProcessTrace(invocation.request_id, invocation.traceparent),
            )
        )
        body = enrollment_body(reply.view)
        return ModuleResult.accepted(body) if reply.accepted else ModuleResult.succeeded(body)

    def _get_my_enrollment(self, invocation: ModuleInvocation) -> ModuleResult:
        view = self._services.get_my_enrollment.execute(_tenant(invocation), invocation.context.account_id)
        return ModuleResult.succeeded(enrollment_body(view))

    def _resolve_membership_context(self, invocation: ModuleInvocation) -> ModuleResult:
        payload = invocation.payload
        context = self._services.resolve_membership_context.execute(
            MembershipQuery(
                tenant_id=_tenant(invocation),
                person_id=identifier(payload, "personId"),
                account_id=invocation.context.account_id,
                site_id=optional_identifier(payload, "siteId"),
            )
        )
        return ModuleResult.succeeded(membership_body(context))
