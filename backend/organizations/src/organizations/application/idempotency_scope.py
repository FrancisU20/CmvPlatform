from dataclasses import dataclass


@dataclass(frozen=True)
class IdempotencyScope:
    tenant_id: str
    account_id: str
    operation: str
    key: str
