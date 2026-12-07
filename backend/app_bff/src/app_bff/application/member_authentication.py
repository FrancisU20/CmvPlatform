from app_bff.application.bff_errors import identity_unavailable, login_rejected
from app_bff.application.identity_attempt_guard import IdentityAttemptGuard
from app_bff.application.identity_rejected import IdentityRejectedError
from app_bff.application.identity_unavailable import IdentityUnavailableError
from app_bff.application.ports.member_identity import MemberIdentity
from app_bff.domain.identity_input import IdentityInput
from app_bff.domain.identity_operation import IdentityOperation
from app_bff.domain.token_set import TokenSet


class MemberAuthentication:
    def __init__(self, identity: MemberIdentity, guard: IdentityAttemptGuard) -> None:
        self._identity = identity
        self._guard = guard

    def execute(self, operation: IdentityOperation, credentials: IdentityInput, address: str) -> TokenSet | None:
        self._guard.check(operation, credentials.email, address)
        try:
            return self._dispatch(operation, credentials)
        except IdentityRejectedError:
            if operation.requests_delivery:
                return None
            raise login_rejected() from None
        except IdentityUnavailableError:
            raise identity_unavailable() from None

    def _dispatch(self, operation: IdentityOperation, credentials: IdentityInput) -> TokenSet | None:
        email, password, code = credentials.email, credentials.password, credentials.code
        match operation:
            case IdentityOperation.REGISTER:
                self._identity.register(email, password)
            case IdentityOperation.CONFIRM:
                self._identity.confirm(email, code)
            case IdentityOperation.RESEND:
                self._identity.resend(email)
            case IdentityOperation.LOGIN:
                return self._identity.login(email, password)
            case IdentityOperation.REQUEST_RECOVERY:
                self._identity.request_password_reset(email)
            case IdentityOperation.COMPLETE_RECOVERY:
                self._identity.reset_password(email, code, password)
        return None
