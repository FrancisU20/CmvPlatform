from http import HTTPStatus
from typing import Final

from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response

from app_bff.application.web_identity_guard import IDENTITY_CHALLENGE_SECONDS, client_address, cloudfront_address
from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.identity_operation import IdentityOperation
from app_bff.domain.mobile_session_view import MobileSessionView
from app_bff.domain.problem_code import ProblemCode
from app_bff.entrypoints.direct_identity_services import DirectIdentityServices
from app_bff.entrypoints.http_payload import NO_STORE, json_response, timestamp
from app_bff.entrypoints.identity_payload import read_identity, read_refresh
from app_bff.entrypoints.session_cookie import expired_cookie, host_cookie, read_cookie, session_cookie

IDENTITY_BINDER_COOKIE: Final = "__Host-cmv_identity"
EDGE_PROOF_HEADER: Final = "x-cmv-auth-origin"
EDGE_ADDRESS_HEADER: Final = "cloudfront-viewer-address"


def _operation(action: str) -> IdentityOperation:
    try:
        return IdentityOperation(action)
    except ValueError:
        raise BffError(ProblemCode.ROUTE_NOT_FOUND, ErrorKind.NOT_FOUND) from None


def _web_address(app: APIGatewayHttpResolver, services: DirectIdentityServices) -> str:
    headers = app.current_event.headers
    return cloudfront_address(
        services.edge_secret, headers.get(EDGE_PROOF_HEADER) or "", headers.get(EDGE_ADDRESS_HEADER) or ""
    )


def _mobile_address(app: APIGatewayHttpResolver) -> str:
    event = app.current_event
    if event.headers.get("origin") is not None:
        raise BffError(ProblemCode.ORIGIN_REJECTED, ErrorKind.FORBIDDEN)
    return client_address(event.request_context.http.source_ip)


def _no_content() -> Response[str]:
    return Response(status_code=HTTPStatus.NO_CONTENT, headers=NO_STORE)


def _mobile_response(session: MobileSessionView) -> Response[str]:
    return json_response(
        HTTPStatus.OK,
        {
            "accessToken": session.access_token,
            "refreshToken": session.refresh_token,
            "expiresAt": timestamp(session.expires_at),
        },
    )


def register_direct_web_routes(app: APIGatewayHttpResolver, services: DirectIdentityServices) -> None:
    @app.get("/web/auth/bootstrap")
    def bootstrap() -> Response[str]:
        _web_address(app, services)
        challenge = services.web_guard.start()
        response = json_response(HTTPStatus.OK, {"csrfToken": challenge.csrf_token})
        response.cookies.append(host_cookie(IDENTITY_BINDER_COOKIE, challenge.binder, IDENTITY_CHALLENGE_SECONDS))
        return response

    @app.post("/web/auth/<action>")
    def web_identity(action: str) -> Response[str]:
        operation = _operation(action)
        address = _web_address(app, services)
        event = app.current_event
        services.web_guard.check(
            event.headers.get("origin"),
            read_cookie(event.cookies, IDENTITY_BINDER_COOKIE),
            event.headers.get("x-csrf-token"),
        )
        credentials = read_identity(operation, event.body, event.headers.get("content-type"))
        tokens = services.web.execute(operation, credentials, address)
        response = _no_content()
        if tokens is not None:
            grant = services.web_sessions.execute(tokens)
            response.cookies.extend(
                [
                    session_cookie(grant.cookie_secret, grant.max_age_seconds),
                    expired_cookie(IDENTITY_BINDER_COOKIE),
                ]
            )
        return response


def register_direct_mobile_routes(app: APIGatewayHttpResolver, services: DirectIdentityServices) -> None:
    @app.post("/m/auth/refresh")
    def refresh() -> Response[str]:
        services.attempts.check_origin(_mobile_address(app))
        event = app.current_event
        credential = read_refresh(event.body, event.headers.get("content-type"))
        return _mobile_response(services.mobile_sessions.refresh(credential))

    @app.post("/m/auth/logout")
    def logout() -> Response[str]:
        services.attempts.check_origin(_mobile_address(app))
        event = app.current_event
        services.mobile_sessions.logout(read_refresh(event.body, event.headers.get("content-type")))
        return _no_content()

    @app.post("/m/auth/<action>")
    def mobile_identity(action: str) -> Response[str]:
        operation = _operation(action)
        address = _mobile_address(app)
        event = app.current_event
        credentials = read_identity(operation, event.body, event.headers.get("content-type"))
        tokens = services.mobile.execute(operation, credentials, address)
        return _no_content() if tokens is None else _mobile_response(services.mobile_sessions.issue(tokens))
