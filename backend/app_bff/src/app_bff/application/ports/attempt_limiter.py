from typing import Protocol


class AttemptLimiter(Protocol):
    def retry_after(self, account_id: str, bucket: str, now: int) -> int | None: ...
