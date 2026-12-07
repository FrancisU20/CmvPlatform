from dataclasses import dataclass, field

from app_bff.application.identity_attempt_guard import IdentityAttemptGuard
from app_bff.application.member_authentication import MemberAuthentication
from app_bff.application.mobile_identity_sessions import MobileIdentitySessions
from app_bff.application.open_web_identity_session import OpenWebIdentitySession
from app_bff.application.web_identity_guard import WebIdentityGuard


@dataclass(frozen=True)
class DirectIdentityServices:
    web: MemberAuthentication
    mobile: MemberAuthentication
    web_guard: WebIdentityGuard
    web_sessions: OpenWebIdentitySession
    mobile_sessions: MobileIdentitySessions
    attempts: IdentityAttemptGuard
    edge_secret: str = field(repr=False)
