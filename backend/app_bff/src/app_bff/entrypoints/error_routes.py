from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response

from app_bff.domain.bff_error import BffError
from app_bff.domain.error_kind import ErrorKind
from app_bff.domain.problem_code import ProblemCode
from app_bff.entrypoints.problem_response import problem_response


def register_error_handlers(app: APIGatewayHttpResolver) -> None:
    @app.not_found
    def handle_not_found(_: Exception) -> Response[str]:
        return problem_response(
            BffError(ProblemCode.ROUTE_NOT_FOUND, ErrorKind.NOT_FOUND), app.current_event.request_context.request_id
        )
