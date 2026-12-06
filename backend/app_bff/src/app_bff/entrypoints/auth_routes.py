from http import HTTPStatus
from typing import Final

from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response

from app_bff.application.session_grant import SessionGrant
from app_bff.application.web_mutation import WebMutation
from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.problem_code import ProblemCode
from app_bff.entrypoints.bff_services import BffServices
from app_bff.entrypoints.http_payload import JSON_MEDIA_TYPE, NO_STORE, json_response
from app_bff.entrypoints.request_middleware import REDIRECTED_ERROR_CONTEXT
from app_bff.entrypoints.session_cookie import (
    LOGIN_BINDER_COOKIE,
    SESSION_COOKIE,
    expired_cookie,
    login_binder_cookie,
    read_cookie,
    session_cookie,
)

MAX_CODE_LENGTH: Final = 2048
MIN_STATE_LENGTH: Final = 16
MAX_STATE_LENGTH: Final = 512


def _bounded(value: str | None, minimum: int, maximum: int) -> str:
    if value is None or not minimum <= len(value) <= maximum:
        raise BffError(ProblemCode.REQUEST_INVALID, ErrorKind.VALIDATION)
    return value


def web_mutation(app: APIGatewayHttpResolver) -> WebMutation:
    event = app.current_event
    return WebMutation(
        cookie_secret=read_cookie(event.cookies, SESSION_COOKIE),
        origin=event.headers.get("origin"),
        csrf_token=event.headers.get("x-csrf-token"),
    )


def _complete_login(app: APIGatewayHttpResolver, services: BffServices) -> SessionGrant:
    event = app.current_event
    code = _bounded(event.get_query_string_value("code"), 1, MAX_CODE_LENGTH)
    state = _bounded(event.get_query_string_value("state"), MIN_STATE_LENGTH, MAX_STATE_LENGTH)
    return services.complete_login.execute(code, state, read_cookie(event.cookies, LOGIN_BINDER_COOKIE))


def register_auth_routes(app: APIGatewayHttpResolver, services: BffServices) -> None:
    @app.get("/auth/login")
    def start_login() -> Response[str]:
        redirect = services.start_login.execute()
        return Response(
            status_code=HTTPStatus.FOUND,
            headers={"Location": redirect.location, **NO_STORE},
            cookies=[login_binder_cookie(redirect.binder)],
        )

    @app.get("/auth/callback")
    def complete_login() -> Response[str]:
        try:
            grant = _complete_login(app, services)
        except BffError as error:
            app.context[REDIRECTED_ERROR_CONTEXT] = error
            return Response(
                status_code=HTTPStatus.FOUND,
                headers={"Location": services.complete_login.failure_location(error.code), **NO_STORE},
                cookies=[expired_cookie(LOGIN_BINDER_COOKIE)],
            )
        return Response(
            status_code=HTTPStatus.FOUND,
            headers={"Location": grant.location, **NO_STORE},
            cookies=[session_cookie(grant.cookie_secret, grant.max_age_seconds), expired_cookie(LOGIN_BINDER_COOKIE)],
        )

    @app.post("/auth/logout")
    def logout() -> Response[str]:
        services.logout_web.execute(web_mutation(app))
        location = services.logout_web.logout_location()
        if JSON_MEDIA_TYPE in (app.current_event.headers.get("accept") or ""):
            response = json_response(HTTPStatus.OK, {"logoutUrl": location})
            response.cookies.append(expired_cookie(SESSION_COOKIE))
            return response
        return Response(
            status_code=HTTPStatus.FOUND,
            headers={"Location": location, **NO_STORE},
            cookies=[expired_cookie(SESSION_COOKIE)],
        )
