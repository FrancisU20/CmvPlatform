from http import HTTPStatus

from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response

from app_bff.entrypoints.auth_routes import web_mutation
from app_bff.entrypoints.bff_services import BffServices
from app_bff.entrypoints.http_payload import NO_STORE, json_response, timestamp
from app_bff.entrypoints.mobile_claims_reader import mobile_claims
from app_bff.entrypoints.session_cookie import SESSION_COOKIE, expired_cookie, read_cookie


def _authorizer_claims(app: APIGatewayHttpResolver) -> dict[str, str] | None:
    authorizer = app.current_event.request_context.authorizer
    return authorizer.jwt_claim if authorizer else None


def register_session_routes(app: APIGatewayHttpResolver, services: BffServices) -> None:
    @app.get("/web/session")
    def get_web_session() -> Response[str]:
        view = services.get_web_session.execute(read_cookie(app.current_event.cookies, SESSION_COOKIE))
        return json_response(
            HTTPStatus.OK,
            {"authenticated": True, "csrfToken": view.csrf_token, "expiresAt": timestamp(view.expires_at)},
        )

    @app.post("/web/session/revoke-all")
    def revoke_all_web() -> Response[str]:
        services.revoke_all_web.execute(web_mutation(app))
        return Response(status_code=HTTPStatus.NO_CONTENT, headers=NO_STORE, cookies=[expired_cookie(SESSION_COOKIE)])

    @app.get("/m/session")
    def get_mobile_session() -> Response[str]:
        claims = services.mobile_authenticator.authenticate(mobile_claims(_authorizer_claims(app)))
        return json_response(HTTPStatus.OK, {"authenticated": True, "expiresAt": timestamp(claims.expires_at)})

    @app.post("/m/session/revoke-all")
    def revoke_all_mobile() -> Response[str]:
        claims = services.mobile_authenticator.authenticate(mobile_claims(_authorizer_claims(app)))
        services.revoke_account.execute(claims.subject)
        return Response(status_code=HTTPStatus.NO_CONTENT, headers=NO_STORE)
