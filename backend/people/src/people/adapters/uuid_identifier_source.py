import uuid


class UuidIdentifierSource:
    def new_identifier(self) -> str:
        return str(uuid.uuid4())
