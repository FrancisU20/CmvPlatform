import secrets
from typing import Final

SECRET_BYTES: Final = 32


class TokenSecretSource:
    def new_secret(self) -> str:
        return secrets.token_urlsafe(SECRET_BYTES)
