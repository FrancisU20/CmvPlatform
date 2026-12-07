from collections.abc import Mapping
from typing import TypedDict


class CognitoTriggerEvent(TypedDict):
    version: str
    triggerSource: str
    userPoolId: str
    callerContext: Mapping[str, str]
    request: Mapping[str, Mapping[str, str]]
    response: dict[str, object]
