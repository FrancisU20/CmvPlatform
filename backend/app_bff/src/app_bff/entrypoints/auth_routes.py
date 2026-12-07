from http import HTTPStatus

from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response

from app_bff.application.web_mutation import WebMutation
from app_bff.entrypoints.bff_services import BffServices
from app_bff.entrypoints.http_payload import NO_STORE
from app_bff.entrypoints.session_cookie import SESSION_COOKIE, expired_cookie, read_cookie


def web_mutation(app: APIGatewayHttpResolver) -> WebMutation:
    event = app.current_event
    return WebMutation(
        cookie_secret=read_cookie(event.cookies, SESSION_COOKIE),
        origin=event.headers.get("origin"),
        csrf_token=event.headers.get("x-csrf-token"),
    )


def register_auth_routes(app: APIGatewayHttpResolver, services: BffServices) -> None:
    @app.post("/web/session/logout")
    def logout() -> Response[str]:
        services.logout_web.execute(web_mutation(app))
        return Response(status_code=HTTPStatus.NO_CONTENT, headers=NO_STORE, cookies=[expired_cookie(SESSION_COOKIE)])
