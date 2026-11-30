from collections.abc import Mapping

from app_bff.domain.mobile_claims import MobileClaims


def mobile_claims(claims: Mapping[str, str] | None) -> MobileClaims | None:
    if not claims:
        return None
    try:
        return MobileClaims(
            subject=claims["sub"],
            client_id=claims["client_id"],
            token_use=claims["token_use"],
            issued_at=int(claims["iat"]),
            expires_at=int(claims["exp"]),
        )
    except KeyError, ValueError:
        return None
