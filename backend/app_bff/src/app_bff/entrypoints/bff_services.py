from dataclasses import dataclass

from app_bff.application.complete_web_login import CompleteWebLogin
from app_bff.application.get_web_session import GetWebSession
from app_bff.application.logout_web import LogoutWeb
from app_bff.application.mobile_authenticator import MobileAuthenticator
from app_bff.application.revoke_account_sessions import RevokeAccountSessions
from app_bff.application.revoke_all_web_sessions import RevokeAllWebSessions
from app_bff.application.start_web_login import StartWebLogin


@dataclass(frozen=True)
class BffServices:
    start_login: StartWebLogin
    complete_login: CompleteWebLogin
    get_web_session: GetWebSession
    logout_web: LogoutWeb
    revoke_all_web: RevokeAllWebSessions
    mobile_authenticator: MobileAuthenticator
    revoke_account: RevokeAccountSessions
