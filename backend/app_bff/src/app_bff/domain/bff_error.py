from app_bff.domain.error_kind import ErrorKind


class BffError(Exception):
    def __init__(self, code: str, kind: ErrorKind, retry_after_seconds: int | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.kind = kind
        self.retry_after_seconds = retry_after_seconds
