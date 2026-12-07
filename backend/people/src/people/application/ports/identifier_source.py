from typing import Protocol


class IdentifierSource(Protocol):
    def new_identifier(self) -> str: ...
