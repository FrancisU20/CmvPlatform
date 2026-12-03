def revoked(issued_at: int, revoked_before: int | None) -> bool:
    return revoked_before is not None and issued_at < revoked_before
