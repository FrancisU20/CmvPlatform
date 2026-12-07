from enum import StrEnum


class KeyPurpose(StrEnum):
    SESSION_TOKENS = "cmvplatform/app-bff/session-tokens"
    CSRF = "cmvplatform/app-bff/csrf"
    IDENTITY_ATTEMPTS = "cmvplatform/app-bff/identity-attempts"
