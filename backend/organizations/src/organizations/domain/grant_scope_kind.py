from enum import StrEnum


class GrantScopeKind(StrEnum):
    ORGANIZATION = "Organization"
    SITE = "Site"
    RESOURCE = "Resource"
