import hmac
from typing import Final

import jwt

from app_bff.adapters.signing_key_source import SigningKeySource
from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError

ALGORITHMS: Final = ["RS256"]
REQUIRED_CLAIMS: Final = ["exp", "iat", "sub", "aud", "iss"]
ID_TOKEN_USE: Final = "id"


class JwksIdTokenVerifier:
    def __init__(self, keys: SigningKeySource, issuer: str, audience: str) -> None:
        self._keys = keys
        self._issuer = issuer
        self._audience = audience

    def account_id(self, id_token: str, expected_nonce: str) -> str:
        try:
            key = self._keys.get_signing_key_from_jwt(id_token)
        except jwt.PyJWKClientConnectionError as error:
            raise IdentityUnavailableError from error
        except jwt.PyJWTError as error:
            raise IdentityRejectedError from error
        try:
            claims = jwt.decode(
                id_token,
                key=key,
                algorithms=ALGORITHMS,
                audience=self._audience,
                issuer=self._issuer,
                options={"require": REQUIRED_CLAIMS},
            )
        except jwt.PyJWTError as error:
            raise IdentityRejectedError from error
        nonce = claims.get("nonce")
        if claims.get("token_use") != ID_TOKEN_USE or not isinstance(nonce, str):
            raise IdentityRejectedError
        if not hmac.compare_digest(nonce, expected_nonce):
            raise IdentityRejectedError
        return str(claims["sub"])
