from dataclasses import dataclass

from app_bff.application.identity_rejected import IdentityRejectedError

from app_bff_doubles.fake_identity_provider import FakeIdentityProvider


@dataclass
class FakeIdTokenVerifier:
    identity: FakeIdentityProvider
    account: str
    tampered_nonce: bool = False

    def account_id(self, id_token: str, expected_nonce: str) -> str:
        if self.tampered_nonce or expected_nonce != self.identity.issued_nonce or not id_token:
            raise IdentityRejectedError
        return self.account
