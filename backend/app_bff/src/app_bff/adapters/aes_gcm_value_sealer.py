import os
from typing import Final

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app_bff.adapters.key_purpose import KeyPurpose
from app_bff.adapters.key_ring import KeyRing
from app_bff.application.sealed_value_rejected import SealedValueRejectedError
from app_bff.domain.sealed_value import SealedValue

NONCE_BYTES: Final = 12


class AesGcmValueSealer:
    def __init__(self, key_ring: KeyRing) -> None:
        self._key_ring = key_ring

    def seal(self, plaintext: bytes, associated_data: bytes) -> SealedValue:
        key_id = self._key_ring.active_key_id
        nonce = os.urandom(NONCE_BYTES)
        ciphertext = AESGCM(self._key(key_id)).encrypt(nonce, plaintext, self._bound(associated_data, key_id))
        return SealedValue(key_id=key_id, nonce=nonce, ciphertext=ciphertext)

    def unseal(self, sealed: SealedValue, associated_data: bytes) -> bytes:
        try:
            return AESGCM(self._key(sealed.key_id)).decrypt(
                sealed.nonce, sealed.ciphertext, self._bound(associated_data, sealed.key_id)
            )
        except InvalidTag as error:
            raise SealedValueRejectedError from error

    def _key(self, key_id: str) -> bytes:
        key = self._key_ring.derived(key_id, KeyPurpose.SESSION_TOKENS)
        if key is None:
            raise SealedValueRejectedError
        return key

    @staticmethod
    def _bound(associated_data: bytes, key_id: str) -> bytes:
        return associated_data + b"|" + key_id.encode()
