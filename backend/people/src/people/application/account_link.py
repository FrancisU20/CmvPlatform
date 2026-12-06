from dataclasses import dataclass


@dataclass(frozen=True)
class AccountLink:
    person_id: str
    confirmed: bool
    person_exists: bool
