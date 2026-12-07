import jwt

from app_bff.adapters.jwks_id_token_verifier import ALGORITHMS
from app_bff.adapters.signing_key_source import SigningKeySource
from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.domain.mobile_claims import MobileClaims
from app_bff.domain.mobile_claims_reader import mobile_claims


class JwksAccessTokenVerifier:
    def __init__(self, keys: SigningKeySource, issuer: str) -> None:
        self._keys = keys
        self._issuer = issuer

    def claims(self, access_token: str) -> MobileClaims:
        try:
            key = self._keys.get_signing_key_from_jwt(access_token)
            verified = jwt.decode(
                access_token,
                key=key,
                algorithms=ALGORITHMS,
                issuer=self._issuer,
                options={"verify_aud": False, "require": ["iss"]},
            )
            claims = mobile_claims(verified)
        except jwt.PyJWKClientConnectionError:
            raise IdentityUnavailableError from None
        except jwt.PyJWTError:
            raise IdentityRejectedError from None
        if claims is None:
            raise IdentityRejectedError
        return claims
