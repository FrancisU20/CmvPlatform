from collections.abc import Mapping

from app_bff.domain.mobile_claims import MobileClaims


def mobile_claims(claims: Mapping[str, str | int] | None) -> MobileClaims | None:
    if not claims:
        return None
    try:
        return MobileClaims(
            subject=str(claims["sub"]),
            client_id=str(claims["client_id"]),
            token_use=str(claims["token_use"]),
            issued_at=int(claims["iat"]),
            expires_at=int(claims["exp"]),
            authenticated_at=int(claims["auth_time"]),
            family=str(claims["origin_jti"]),
            scopes=frozenset(str(claims["scope"]).split()),
        )
    except KeyError, ValueError:
        return None
