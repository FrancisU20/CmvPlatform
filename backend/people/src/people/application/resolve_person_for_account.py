from people.application.ports.person_repository import PersonRepository


class ResolvePersonForAccount:
    def __init__(self, people: PersonRepository) -> None:
        self._people = people

    def execute(self, tenant_id: str, account_id: str) -> str | None:
        link = self._people.find_link(tenant_id, account_id)
        if link is None or not (link.confirmed and link.person_exists):
            return None
        return link.person_id
