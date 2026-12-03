from enum import StrEnum


class ModuleTable(StrEnum):
    APP_BFF = "app-bff"
    ORGANIZATIONS = "organizations"
    PEOPLE = "people"
    HOUSEHOLDS = "households"
    DOCUMENT_VERIFICATION = "document-verification"
    EMAIL = "email"
