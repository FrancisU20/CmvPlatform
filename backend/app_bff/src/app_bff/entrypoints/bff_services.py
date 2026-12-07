from dataclasses import dataclass

from app_bff.application.get_web_session import GetWebSession
from app_bff.application.invoke_tenant_operation import InvokeTenantOperation
from app_bff.application.logout_web import LogoutWeb
from app_bff.application.mobile_authenticator import MobileAuthenticator
from app_bff.application.resolve_request_context import ResolveRequestContext
from app_bff.application.revoke_account_sessions import RevokeAccountSessions
from app_bff.application.revoke_all_web_sessions import RevokeAllWebSessions
from app_bff.application.web_caller import WebCaller
from app_bff.entrypoints.direct_identity_services import DirectIdentityServices


@dataclass(frozen=True)
class BffServices:
    get_web_session: GetWebSession
    logout_web: LogoutWeb
    revoke_all_web: RevokeAllWebSessions
    mobile_authenticator: MobileAuthenticator
    revoke_account: RevokeAccountSessions
    web_caller: WebCaller
    resolve_context: ResolveRequestContext
    tenant_operations: InvokeTenantOperation
    direct_identity: DirectIdentityServices | None
