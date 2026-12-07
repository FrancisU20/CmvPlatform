from dataclasses import dataclass

from app_bff.application.mobile_authenticator import MobileAuthenticator
from app_bff.application.ports.clock import Clock
from app_bff.application.ports.member_identity import MemberIdentity
from app_bff.application.ports.mobile_family_repository import MobileFamilyRepository
from app_bff.application.ports.mobile_token_verifier import MobileTokenVerifier
from app_bff.application.ports.value_sealer import ValueSealer


@dataclass(frozen=True)
class MobileSessionDependencies:
    identity: MemberIdentity
    verifier: MobileTokenVerifier
    authenticator: MobileAuthenticator
    revocations: MobileFamilyRepository
    sealer: ValueSealer
    clock: Clock
