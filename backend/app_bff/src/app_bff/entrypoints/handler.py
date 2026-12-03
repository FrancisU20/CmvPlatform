from functools import cache
from typing import Final

from aws_lambda_powertools.event_handler import APIGatewayHttpResolver
from aws_lambda_powertools.utilities.typing import LambdaContext
from observability.structured_logger import StructuredLogger

from app_bff.entrypoints.bff_settings import BffSettings
from app_bff.entrypoints.composition import build_services
from app_bff.entrypoints.http_app import build_http_app

SERVICE_NAME: Final = "app-bff"

type LambdaEvent = dict[str, object]
type LambdaResult = dict[str, object]


@cache
def _application() -> APIGatewayHttpResolver:
    settings = BffSettings.from_environment()
    return build_http_app(build_services(settings), StructuredLogger(SERVICE_NAME, settings.environment))


def lambda_handler(event: LambdaEvent, context: LambdaContext) -> LambdaResult:
    return _application().resolve(event, context)
