from collections.abc import Callable
from http import HTTPStatus
from typing import Final

from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response

from app_bff.application.bff_errors import privileged_operations_disabled
from app_bff.application.idempotency_requirement import require_idempotency
from app_bff.application.tenant_request import TenantRequest
from app_bff.domain.command_request import CommandRequest
from app_bff.domain.mobile_claims_reader import mobile_claims
from app_bff.domain.module_reply import ModuleReply
from app_bff.domain.request_trace import RequestTrace
from app_bff.domain.tenant_operation import TenantOperation
from app_bff.domain.validated_traceparent import validated_traceparent
from app_bff.entrypoints.auth_routes import web_mutation
from app_bff.entrypoints.bff_services import BffServices
from app_bff.entrypoints.enrollment_body import identifier_parameter, read_enrollment
from app_bff.entrypoints.http_payload import json_response
from app_bff.entrypoints.session_cookie import SESSION_COOKIE, read_cookie

WEB_PREFIX: Final = "/web"
MOBILE_PREFIX: Final = "/m"
ENROLLMENTS_TEMPLATE: Final = "/tenants/{tenantId}/enrollments"
ALL_METHODS: Final = ["GET", "POST", "PUT", "PATCH", "DELETE"]
MEMBERSHIP_FIELDS: Final = ("tenantId", "membershipStatus", "activeSiteId", "primarySiteId")

type CallerReader = Callable[[], str]


def _trace(app: APIGatewayHttpResolver) -> RequestTrace:
    event = app.current_event
    return RequestTrace(event.request_context.request_id, validated_traceparent(event.headers.get("traceparent")))


def _reply(reply: ModuleReply) -> Response[str]:
    return json_response(HTTPStatus.ACCEPTED if reply.accepted else HTTPStatus.OK, reply.body)


def _register_channel(
    app: APIGatewayHttpResolver, services: BffServices, prefix: str, reader: CallerReader, writer: CallerReader
) -> None:
    def tenant_request(operation: TenantOperation, account_id: str, tenant_id: str) -> TenantRequest:
        return TenantRequest(operation, account_id, identifier_parameter(tenant_id), _trace(app))

    @app.get(f"{prefix}/tenants/<tenant_id>/enrollment-options")
    def get_enrollment_options(tenant_id: str) -> Response[str]:
        request = tenant_request(TenantOperation.GET_ENROLLMENT_OPTIONS, reader(), tenant_id)
        return _reply(services.tenant_operations.execute(request))

    @app.post(f"{prefix}/tenants/<tenant_id>/enrollments")
    def start_enrollment(tenant_id: str) -> Response[str]:
        account_id = writer()
        base = tenant_request(TenantOperation.START_ENROLLMENT, account_id, tenant_id)
        body = read_enrollment(app.current_event.body)
        idempotency = require_idempotency(
            app.current_event.headers.get("idempotency-key"),
            CommandRequest("POST", f"{prefix}{ENROLLMENTS_TEMPLATE}", {"tenantId": base.tenant_id}, body),
        )
        request = TenantRequest(base.operation, account_id, base.tenant_id, base.trace, None, idempotency, body)
        return _reply(services.tenant_operations.execute(request))

    @app.get(f"{prefix}/tenants/<tenant_id>/enrollments/me")
    def get_my_enrollment(tenant_id: str) -> Response[str]:
        request = tenant_request(TenantOperation.GET_MY_ENROLLMENT, reader(), tenant_id)
        return _reply(services.tenant_operations.execute(request))

    @app.get(f"{prefix}/tenants/<tenant_id>/membership")
    def get_membership(tenant_id: str) -> Response[str]:
        base = tenant_request(TenantOperation.RESOLVE_MEMBERSHIP_CONTEXT, reader(), tenant_id)
        site_id = app.current_event.get_query_string_value("siteId")
        selected_site = None if site_id is None else identifier_parameter(site_id)
        request = TenantRequest(base.operation, base.account_id, base.tenant_id, base.trace, selected_site)
        membership = services.resolve_context.execute(request).membership
        return json_response(HTTPStatus.OK, {field: membership.get(field) for field in MEMBERSHIP_FIELDS})

    @app.route(f"{prefix}/admin/.+", method=ALL_METHODS)
    def privileged_operation() -> Response[str]:
        reader()
        raise privileged_operations_disabled()


def register_tenant_routes(app: APIGatewayHttpResolver, services: BffServices) -> None:
    def web_reader() -> str:
        return services.web_caller.reader(read_cookie(app.current_event.cookies, SESSION_COOKIE))

    def web_writer() -> str:
        return services.web_caller.writer(web_mutation(app))

    def mobile_reader() -> str:
        authorizer = app.current_event.request_context.authorizer
        claims = authorizer.jwt_claim if authorizer else None
        return services.mobile_authenticator.authenticate(mobile_claims(claims)).subject

    _register_channel(app, services, WEB_PREFIX, web_reader, web_writer)
    _register_channel(app, services, MOBILE_PREFIX, mobile_reader, mobile_reader)
