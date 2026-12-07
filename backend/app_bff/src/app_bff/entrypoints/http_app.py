from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from observability.structured_logger import StructuredLogger

from app_bff.entrypoints.auth_routes import register_auth_routes
from app_bff.entrypoints.bff_services import BffServices
from app_bff.entrypoints.direct_identity_routes import register_direct_mobile_routes, register_direct_web_routes
from app_bff.entrypoints.error_routes import register_error_handlers
from app_bff.entrypoints.request_middleware import request_middleware
from app_bff.entrypoints.session_routes import register_session_routes
from app_bff.entrypoints.tenant_routes import register_tenant_routes


def build_http_app(services: BffServices, logger: StructuredLogger) -> APIGatewayHttpResolver:
    app = APIGatewayHttpResolver()
    app.use([request_middleware(logger)])
    register_auth_routes(app, services)
    if services.direct_identity is not None:
        register_direct_web_routes(app, services.direct_identity)
        register_direct_mobile_routes(app, services.direct_identity)
    register_session_routes(app, services)
    register_tenant_routes(app, services)
    register_error_handlers(app)
    return app
