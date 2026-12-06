from dataclasses import dataclass

from organizations.domain.grant_scope_kind import GrantScopeKind


@dataclass(frozen=True)
class Grant:
    kind: GrantScopeKind
    site_id: str | None
    resource_type: str | None
    resource_id: str | None
    actions: frozenset[str]
