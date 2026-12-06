import json
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Final

from aws_lambda_powertools.event_handler import Response

from app_bff.domain.json_value import JsonValue

JSON_MEDIA_TYPE: Final = "application/json"
NO_STORE: Final = {"Cache-Control": "no-store"}


def timestamp(epoch_seconds: int) -> str:
    return datetime.fromtimestamp(epoch_seconds, UTC).isoformat().replace("+00:00", "Z")


def json_response(status: int, body: Mapping[str, JsonValue]) -> Response[str]:
    return Response(status_code=status, content_type=JSON_MEDIA_TYPE, body=json.dumps(body), headers=NO_STORE)
