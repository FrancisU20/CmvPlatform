from dataclasses import dataclass
from typing import Final

MOBILE_API_SCOPE: Final = "cmv-api/mobile"
COGNITO_SELF_SERVICE_SCOPE: Final = "aws.cognito.signin.user.admin"


@dataclass(frozen=True)
class MobileClaims:
    subject: str
    client_id: str
    token_use: str
    issued_at: int
    expires_at: int
    authenticated_at: int
    family: str
    scopes: frozenset[str]
