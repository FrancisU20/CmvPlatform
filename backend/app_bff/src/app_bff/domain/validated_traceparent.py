import re
from typing import Final

TRACEPARENT_PATTERN: Final = re.compile(r"00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}")
ZERO_TRACE_ID: Final = "0" * 32
ZERO_PARENT_ID: Final = "0" * 16


def validated_traceparent(value: str | None) -> str | None:
    if value is None:
        return None
    matched = TRACEPARENT_PATTERN.fullmatch(value)
    if matched is None or matched.group(1) == ZERO_TRACE_ID or matched.group(2) == ZERO_PARENT_ID:
        return None
    return value
