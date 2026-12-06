import uuid
from typing import Final

PROCESS_NAMESPACE: Final = uuid.UUID("0b6f2a8e-5d1c-5e3a-9f4b-6c7d8e9f0a1b")


def process_reference(tenant_id: str, account_id: str, operation: str, idempotency_key: str) -> str:
    return str(uuid.uuid5(PROCESS_NAMESPACE, f"{tenant_id}:{account_id}:{operation}:{idempotency_key}"))
