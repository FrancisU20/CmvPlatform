from app_bff.application.ports.attempt_limiter import AttemptLimiter
from app_bff.application.ports.clock import Clock
from app_bff.application.ports.module_client import ModuleClient
from app_bff.application.resolve_request_context import ResolveRequestContext
from app_bff.application.tenant_request import TenantRequest
from app_bff.domain.access_catalog import OPERATION_OWNERS, required_context
from app_bff.domain.attempt_policy import ENROLLMENT_BUCKET
from app_bff.domain.bff_error import BffError
from app_bff.domain.context_requirement import ContextRequirement
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.module_call import ModuleCall
from app_bff.domain.module_reply import ModuleReply
from app_bff.domain.problem_code import ProblemCode
from app_bff.domain.request_context import RequestContext


class InvokeTenantOperation:
    def __init__(
        self, modules: ModuleClient, resolver: ResolveRequestContext, limiter: AttemptLimiter, clock: Clock
    ) -> None:
        self._modules = modules
        self._resolver = resolver
        self._limiter = limiter
        self._clock = clock

    def execute(self, request: TenantRequest) -> ModuleReply:
        return self._modules.call(
            OPERATION_OWNERS[request.operation],
            ModuleCall(
                operation=request.operation,
                trace=request.trace,
                context=self._context(request),
                idempotency=request.idempotency,
                payload={**request.payload, "tenantId": request.tenant_id},
            ),
        )

    def _context(self, request: TenantRequest) -> RequestContext:
        if required_context(request.operation) is not ContextRequirement.ACCOUNT_ONLY:
            return self._resolver.execute(request).context
        retry_after = self._limiter.retry_after(request.account_id, ENROLLMENT_BUCKET, self._clock.now())
        if retry_after is not None:
            raise BffError(ProblemCode.TOO_MANY_ATTEMPTS, ErrorKind.RATE_LIMITED, retry_after)
        return RequestContext.account_only(request.account_id, request.tenant_id)
