from typing import Protocol


class SecretSource(Protocol):
    def new_secret(self) -> str: ...
