import base64
import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app_bff.adapters.key_purpose import KeyPurpose

DERIVED_KEY_BYTES: Final = 32
MINIMUM_KEY_BYTES: Final = 32


@dataclass(frozen=True)
class KeyRing:
    active_key_id: str
    keys: Mapping[str, bytes]

    def __post_init__(self) -> None:
        if self.active_key_id not in self.keys:
            raise ValueError("the active key id is not in the key ring")
        if any(len(material) < MINIMUM_KEY_BYTES for material in self.keys.values()):
            raise ValueError("every key must have at least 32 bytes")

    def derived(self, key_id: str, purpose: KeyPurpose) -> bytes | None:
        material = self.keys.get(key_id)
        if material is None:
            return None
        return HKDF(algorithm=hashes.SHA256(), length=DERIVED_KEY_BYTES, salt=None, info=purpose.encode()).derive(
            material
        )

    @classmethod
    def from_json(cls, document: str) -> KeyRing:
        parsed: dict[str, str | dict[str, str]] = json.loads(document)
        active = parsed["activeKeyId"]
        keys = parsed["keys"]
        if not isinstance(active, str) or not isinstance(keys, dict):
            raise ValueError("the key ring document is malformed")
        return cls(active, {key_id: base64.b64decode(value) for key_id, value in keys.items()})
