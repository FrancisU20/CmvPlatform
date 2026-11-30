import time

import jwt
import pytest
from app_bff.adapters.jwks_id_token_verifier import JwksIdTokenVerifier
from app_bff.application.identity_rejected import IdentityRejectedError
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt import PyJWK

ISSUER = "https://cognito-idp.us-east-1.amazonaws.com/us-east-1_synthetic"
AUDIENCE = "synthetic-web-client"
PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class _StaticKeys:
    def get_signing_key_from_jwt(self, token: str) -> PyJWK:
        return PyJWK.from_dict({**jwt.algorithms.RSAAlgorithm.to_jwk(PRIVATE_KEY.public_key(), as_dict=True)}, "RS256")


def _token(**overrides: object) -> str:
    now = int(time.time())
    claims = {
        "sub": "6f1b8d0e-0000-4000-8000-000000000031",
        "aud": AUDIENCE,
        "iss": ISSUER,
        "iat": now,
        "exp": now + 300,
        "token_use": "id",
        "nonce": "expected-nonce",
    }
    return jwt.encode({**claims, **overrides}, PRIVATE_KEY, algorithm="RS256")


def test_verifier_valid_id_token_returns_subject() -> None:
    verifier = JwksIdTokenVerifier(_StaticKeys(), ISSUER, AUDIENCE)

    assert verifier.account_id(_token(), "expected-nonce") == "6f1b8d0e-0000-4000-8000-000000000031"


@pytest.mark.parametrize(
    "overrides", [{"nonce": "other-nonce"}, {"aud": "other-client"}, {"token_use": "access"}, {"iss": "https://x"}]
)
def test_verifier_tampered_claim_rejects(overrides: dict[str, object]) -> None:
    verifier = JwksIdTokenVerifier(_StaticKeys(), ISSUER, AUDIENCE)

    with pytest.raises(IdentityRejectedError):
        verifier.account_id(_token(**overrides), "expected-nonce")
