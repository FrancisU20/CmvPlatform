from app_bff.application.ports.module_client import ModuleClient
from app_bff.application.resolved_membership import ResolvedMembership
from app_bff.application.tenant_request import TenantRequest
from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.json_value import JsonValue
from app_bff.domain.module_call import ModuleCall
from app_bff.domain.module_name import ModuleName
from app_bff.domain.problem_code import ProblemCode
from app_bff.domain.request_context import RequestContext
from app_bff.domain.tenant_operation import TenantOperation

MEMBERSHIP_NOT_FOUND = "MEMBERSHIP_NOT_FOUND"


def _tenant_not_found() -> BffError:
    return BffError(ProblemCode.TENANT_NOT_FOUND, ErrorKind.NOT_FOUND)


def _grants(value: JsonValue) -> tuple[JsonValue, ...]:
    return tuple(value) if isinstance(value, list) else ()


class ResolveRequestContext:
    def __init__(self, modules: ModuleClient) -> None:
        self._modules = modules

    def execute(self, request: TenantRequest) -> ResolvedMembership:
        account_only = RequestContext.account_only(request.account_id, request.tenant_id)
        person = self._modules.call(
            ModuleName.PEOPLE,
            ModuleCall(
                operation=TenantOperation.RESOLVE_PERSON_FOR_ACCOUNT,
                trace=request.trace,
                context=account_only,
                idempotency=None,
                payload={"accountId": request.account_id, "tenantId": request.tenant_id},
            ),
        )
        person_id = person.body.get("personId")
        if not isinstance(person_id, str):
            raise _tenant_not_found()
        try:
            membership = self._modules.call(
                ModuleName.ORGANIZATIONS,
                ModuleCall(
                    operation=TenantOperation.RESOLVE_MEMBERSHIP_CONTEXT,
                    trace=request.trace,
                    context=RequestContext(request.account_id, request.tenant_id, person_id, None, ()),
                    idempotency=None,
                    payload={"tenantId": request.tenant_id, "personId": person_id, "siteId": request.site_id},
                ),
            )
        except BffError as error:
            if error.code == MEMBERSHIP_NOT_FOUND:
                raise _tenant_not_found() from error
            raise
        active_site = membership.body.get("activeSiteId")
        context = RequestContext(
            account_id=request.account_id,
            tenant_id=request.tenant_id,
            person_id=person_id,
            site_id=active_site if isinstance(active_site, str) else None,
            grants=_grants(membership.body.get("grants")),
        )
        return ResolvedMembership(context, membership.body)
