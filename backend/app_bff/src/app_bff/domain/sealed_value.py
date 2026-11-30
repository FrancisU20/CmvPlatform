from dataclasses import dataclass


@dataclass(frozen=True)
class SealedValue:
    key_id: str
    nonce: bytes
    ciphertext: bytes
