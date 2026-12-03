import json
from dataclasses import dataclass


@dataclass(frozen=True)
class LoginSecrets:
    code_verifier: str
    nonce: str

    def to_bytes(self) -> bytes:
        return json.dumps({"verifier": self.code_verifier, "nonce": self.nonce}, separators=(",", ":")).encode()

    @classmethod
    def from_bytes(cls, payload: bytes) -> LoginSecrets:
        secrets: dict[str, str] = json.loads(payload)
        return cls(secrets["verifier"], secrets["nonce"])
