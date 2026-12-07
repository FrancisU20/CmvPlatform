from app_bff.application.ports.clock import Clock
from app_bff.application.ports.secret_source import SecretSource
from app_bff.application.ports.session_repository import SessionRepository
from app_bff.application.ports.value_sealer import ValueSealer
from app_bff.application.session_grant import SessionGrant
from app_bff.domain.secret_digest import secret_digest
from app_bff.domain.session_policy import SESSION_LIFETIME_SECONDS
from app_bff.domain.token_set import TokenSet
from app_bff.domain.web_session import WebSession


class WebSessionIssuer:
    def __init__(self, sessions: SessionRepository, sealer: ValueSealer, secrets: SecretSource, clock: Clock) -> None:
        self._sessions = sessions
        self._sealer = sealer
        self._secrets = secrets
        self._clock = clock

    def open(self, account_id: str, tokens: TokenSet, authenticated_at: int) -> SessionGrant:
        cookie_secret = self._secrets.new_secret()
        session_hash = secret_digest(cookie_secret)
        now = self._clock.now()
        self._sessions.create(
            WebSession(
                session_hash=session_hash,
                account_id=account_id,
                sealed_tokens=self._sealer.seal(tokens.to_bytes(), session_hash.encode()),
                created_at=authenticated_at,
                expires_at=now + SESSION_LIFETIME_SECONDS,
                access_expires_at=tokens.access_expires_at,
                version=1,
            )
        )
        return SessionGrant(cookie_secret, SESSION_LIFETIME_SECONDS)
