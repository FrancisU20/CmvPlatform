import base64
import hashlib
import hmac
from typing import Final

from app_bff.adapters.key_purpose import KeyPurpose
from app_bff.adapters.key_ring import KeyRing

CSRF_LABEL: Final = b"csrf:"
SEPARATOR: Final = "."


class HmacCsrfSigner:
    def __init__(self, key_ring: KeyRing) -> None:
        self._key_ring = key_ring

    def sign(self, session_hash: str) -> str:
        key_id = self._key_ring.active_key_id
        return f"{key_id}{SEPARATOR}{self._mac(key_id, session_hash)}"

    def verify(self, session_hash: str, token: str) -> bool:
        key_id, _, mac = token.partition(SEPARATOR)
        expected = self._mac(key_id, session_hash)
        return bool(mac) and expected is not None and hmac.compare_digest(expected, mac)

    def _mac(self, key_id: str, session_hash: str) -> str | None:
        key = self._key_ring.derived(key_id, KeyPurpose.CSRF)
        if key is None:
            return None
        digest = hmac.new(key, CSRF_LABEL + session_hash.encode(), hashlib.sha256).digest()
        return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
