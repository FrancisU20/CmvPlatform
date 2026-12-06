from collections.abc import Mapping
from dataclasses import dataclass

from messaging.grant_scope_kind import GrantScopeKind
from messaging.invocation_rejected_error import InvocationRejectedError
from messaging.json_value import JsonValue
from messaging.message_fields import mapping, optional_identifier, optional_text, sequence

SCOPE_FIELD = "scope"
ACTIONS_FIELD = "actions"


@dataclass(frozen=True)
class InvocationGrant:
    kind: GrantScopeKind
    site_id: str | None
    resource_type: str | None
    resource_id: str | None
    actions: frozenset[str]

    @classmethod
    def read(cls, grant: JsonValue) -> InvocationGrant:
        if not isinstance(grant, dict):
            raise InvocationRejectedError(SCOPE_FIELD)
        scope = mapping(grant, SCOPE_FIELD)
        actions = sequence(grant, ACTIONS_FIELD)
        if not all(isinstance(action, str) for action in actions):
            raise InvocationRejectedError(ACTIONS_FIELD)
        try:
            kind = GrantScopeKind(str(scope.get("kind")))
        except ValueError as error:
            raise InvocationRejectedError(SCOPE_FIELD) from error
        return cls(
            kind=kind,
            site_id=optional_identifier(scope, "siteId"),
            resource_type=optional_text(scope, "resourceType"),
            resource_id=optional_identifier(scope, "resourceId"),
            actions=frozenset(str(action) for action in actions),
        )

    def to_message(self) -> dict[str, JsonValue]:
        actions: list[JsonValue] = [*sorted(self.actions)]
        return {
            SCOPE_FIELD: {
                "kind": self.kind.value,
                "siteId": self.site_id,
                "resourceType": self.resource_type,
                "resourceId": self.resource_id,
            },
            ACTIONS_FIELD: actions,
        }


def read_grants(context: Mapping[str, JsonValue]) -> tuple[InvocationGrant, ...]:
    return tuple(InvocationGrant.read(grant) for grant in sequence(context, "grants"))
