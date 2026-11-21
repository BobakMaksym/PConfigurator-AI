from asyncio import to_thread
from datetime import UTC, datetime, timedelta

from app.config.settings import PASSWORD_HASH_ITERATIONS, settings
from app.models.sessions import RefreshTokenStatus, SessionModel
from app.repos.session import RefreshTokenRepo, SessionRepo
from app.repos.user import UserRepo
from app.schemas.user import LoginData
from app.services.password import verify_password
from app.services.token import TokenPair, TokenService

# Perform the same password work when an email has no usable credentials.
DUMMY_PASSWORD_HASH = (
    f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}$" + "00" * 16 + "$" + "00" * 32
)


class AuthService:
    def __init__(
        self,
        users: UserRepo,
        sessions: SessionRepo,
        refresh_tokens: RefreshTokenRepo,
        tokens: TokenService,
    ) -> None:
        self.users = users
        self.sessions = sessions
        self.refresh_tokens = refresh_tokens
        self.tokens = tokens
        self.session = users.session

    async def login(self, data: LoginData) -> TokenPair | None:
        async with self.session.begin():
            user = await self.users.get_by_email(data.email)
            password_hash = user.password if user else DUMMY_PASSWORD_HASH
            valid = await to_thread(
                verify_password, data.password.get_secret_value(), password_hash
            )
            if not valid or user is None:
                return None
            user = await self.users.get_for_update(user.id)
            if user is None or not user.active or user.password != password_hash:
                return None
            auth_session = await self.sessions.create(
                user_id=user.id,
                device=data.user_agent[:512] or "unknown device",
                device_name=data.device_name,
                client_name=data.client_name,
                location=data.location,
                expires_at=datetime.now(UTC)
                + timedelta(seconds=settings.AUTH_SESSION_TTL_SECONDS),
            )
            return await self._issue(auth_session)

    async def refresh(self, raw_token: str) -> TokenPair | None:
        token_hash = self.tokens.hash_refresh(raw_token)
        async with self.session.begin():
            auth_session = await self._lock_session(token_hash)
            now = datetime.now(UTC)
            if (
                auth_session is None
                or auth_session.revoked_at is not None
                or auth_session.expires_at <= now
            ):
                return None
            token = await self.refresh_tokens.get_by_hash(token_hash)
            if token is None:
                return None
            if token.status == RefreshTokenStatus.used:
                auth_session.revoked_at = now
                await self.refresh_tokens.remove_active(auth_session.id)
                return None
            if token.expires_at <= now:
                return None
            token.status = RefreshTokenStatus.used
            token.used_at = now
            await self.session.flush()
            return await self._issue(auth_session)

    async def logout(self, raw_token: str) -> None:
        token_hash = self.tokens.hash_refresh(raw_token)
        async with self.session.begin():
            auth_session = await self._lock_session(token_hash)
            token = await self.refresh_tokens.get_by_hash(token_hash)
            if auth_session and token and auth_session.revoked_at is None:
                auth_session.revoked_at = datetime.now(UTC)
                await self.refresh_tokens.remove_active(auth_session.id)

    async def _lock_session(self, token_hash: str) -> SessionModel | None:
        session_id = await self.refresh_tokens.locate_session(token_hash)
        if session_id is None:
            return None
        return await self.sessions.get_for_update(session_id)

    async def _issue(self, auth_session: SessionModel) -> TokenPair:
        pair = self.tokens.issue(
            auth_session.user_id, auth_session.id, auth_session.expires_at
        )
        await self.refresh_tokens.create(
            session_id=auth_session.id,
            token_hash=self.tokens.hash_refresh(pair.refresh),
            expires_at=auth_session.expires_at,
        )
        return pair
