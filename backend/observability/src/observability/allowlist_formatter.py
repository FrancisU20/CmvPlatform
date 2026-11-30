import json
import logging
from datetime import UTC, datetime
from typing import Final, override

from aws_lambda_powertools.logging.formatter import LambdaPowertoolsFormatter

from observability.log_field import LogField

ALLOWED_FIELDS: Final = frozenset(LogField)
STANDARD_RECORD_ATTRIBUTES: Final = frozenset(vars(logging.makeLogRecord({})))


class AllowlistFormatter(LambdaPowertoolsFormatter):
    @override
    def format(self, record: logging.LogRecord) -> str:
        extras = {key: value for key, value in vars(record).items() if key not in STANDARD_RECORD_ATTRIBUTES}
        candidates = {**self.get_current_keys(), **extras}
        allowed = {key: value for key, value in candidates.items() if key in ALLOWED_FIELDS and value is not None}
        entry = {
            **allowed,
            LogField.TIMESTAMP: datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            LogField.LEVEL: record.levelname,
        }
        return json.dumps(entry, separators=(",", ":"), default=str)
