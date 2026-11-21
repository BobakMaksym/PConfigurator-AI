import logging
from asyncio import to_thread
from datetime import UTC, datetime, timedelta
from hmac import compare_digest, digest
from secrets import randbelow
from typing import Literal

from aiosmtplib.errors import SMTPException

from app.config.settings import Settings
from app.exception import AccessDeniedError
from app.models import UserModel
from app.repos.session import RefreshTokenRepo, SessionRepo
from app.repos.user import EmailVerificationCodeRepo, PasswordResetCodeRepo, UserRepo
from app.schemas.user import UserProfileUpdate, UserRead, UserRegister
from app.services.email import EmailService
from app.services.password import hash_password, verify_password

logger = logging.getLogger(__name__)
CodePurpose = Literal["registration", "deletion", "password_reset"]
CODE_TITLES: dict[CodePurpose, str] = {
    "registration": "Підтвердження реєстрації",
    "deletion": "Підтвердження видалення акаунта",
    "password_reset": "Скидання пароля",
}


class UserService:
    def __init__(
        self,
        users: UserRepo,
        codes: EmailVerificationCodeRepo,
        password_reset_codes: PasswordResetCodeRepo,
        email_service: EmailService,
        settings: Settings,
        sessions: SessionRepo,
        refresh_tokens: RefreshTokenRepo,
    ) -> None:
        self.session = users.session
        self.users = users
        self.codes = codes
        self.password_reset_codes = password_reset_codes
        self.email_service = email_service
        self.sessions = sessions
        self.refresh_tokens = refresh_tokens
        secret = settings.USER_CODE_SECRET
        if secret is None or len(secret.get_secret_value()) < 32:
            raise ValueError("USER_CODE_SECRET must contain at least 32 bytes")
        self.code_secret = secret.get_secret_value()
        self.code_ttl_minutes = settings.USER_CODE_TTL_MINUTES
        self.code_max_attempts = settings.USER_CODE_MAX_ATTEMPTS

    async def get(self, user_id: int) -> UserRead:
        user = await self.session.get(UserModel, user_id)
        if user is None or not user.active:
            raise AccessDeniedError("Account unavailable")
        return UserRead.model_validate(user)

    async def register(self, data: UserRegister) -> UserRead:
        password_hash = await to_thread(hash_password, data.password.get_secret_value())
        async with self.session.begin():
            user = await self.users.create(
                username=data.username,
                email=data.email,
                password=password_hash,
                first_name=data.first_name,
                last_name=data.last_name,
                active=False,
                is_admin=False,
            )
            profile = UserRead.model_validate(user)
            code = await self._issue_code(user, "registration")
        await self._send_code(profile.email, "registration", code)
        return profile

    async def resend_registration_code(self, email: str) -> None:
        async with self.session.begin():
            user = await self.users.get_by_email(email, for_update=True)
            if user is None or user.active:
                return
            code = await self._issue_code(user, "registration")
        await self._send_code(email, "registration", code)

    async def confirm_registration(self, email: str, code: str) -> bool:
        async with self.session.begin():
            user = await self.users.get_by_email(email, for_update=True)
            if user is None or user.active:
                return False
            if not await self._check_code(user.id, code, "registration"):
                return False
            user.active = True
            user.email_verified = True
            await self.codes.remove_for_user(user.id)
            return True

    async def update_profile(self, user_id: int, profile: UserProfileUpdate) -> UserRead:
        changes = profile.model_dump(exclude_unset=True)
        if not changes:
            return await self.get(user_id)
        user = await self.users.update_active_profile(user_id, **changes)
        if user is None:
            raise AccessDeniedError("Account unavailable")
        result = UserRead.model_validate(user)
        await self.session.commit()
        return result

    async def request_deletion(self, user_id: int, current_password: str) -> None:
        async with self.session.begin():
            user = await self._reauthenticate(user_id, current_password)
            if not user.email_verified:
                raise AccessDeniedError("Account email must be verified")
            email = user.email
            code = await self._issue_code(user, "deletion")
        await self._send_code(email, "deletion", code)

    async def confirm_deletion(
        self, user_id: int, current_password: str, code: str
    ) -> bool:
        async with self.session.begin():
            user = await self._reauthenticate(user_id, current_password)
            if not user.email_verified or not await self._check_code(
                user_id, code, "deletion"
            ):
                return False
            # Match the session lock order used by bulk revocation before cascade.
            await self.sessions.for_user_for_update(user_id)
            await self.users.delete(user_id)
            return True

    async def request_password_reset(self, email: str) -> None:
        async with self.session.begin():
            user = await self.users.get_by_email(email, for_update=True)
            if user is None or not user.active or not user.email_verified:
                return
            code = await self._issue_code(user, "password_reset")
        await self._send_code(email, "password_reset", code)

    async def confirm_password_reset(
        self, email: str, code: str, new_password: str
    ) -> bool:
        async with self.session.begin():
            user = await self.users.get_by_email(email, for_update=True)
            if user is None or not user.active or not user.email_verified:
                return False
            if not await self._check_code(user.id, code, "password_reset"):
                return False
            await self._set_password(user, new_password)
            return True

    async def change_password(
        self, user_id: int, current_password: str, new_password: str
    ) -> None:
        async with self.session.begin():
            user = await self._reauthenticate(user_id, current_password)
            await self._set_password(user, new_password)

    async def _set_password(self, user: UserModel, new_password: str) -> None:
        user.password = await to_thread(hash_password, new_password)
        await self.password_reset_codes.remove_for_user(user.id)
        sessions = await self.sessions.for_user_for_update(user.id)
        now = datetime.now(UTC)
        active_sessions = []
        for auth_session in sessions:
            if auth_session.revoked_at is None:
                auth_session.revoked_at = now
                active_sessions.append(auth_session.id)
        await self.refresh_tokens.remove_active(*active_sessions)

    async def _require_user(self, user_id: int) -> UserModel:
        user = await self.users.get_for_update(user_id)
        if user is None or not user.active:
            raise AccessDeniedError("Account unavailable")
        return user

    async def _reauthenticate(self, user_id: int, password: str) -> UserModel:
        user = await self._require_user(user_id)
        if not await to_thread(verify_password, password, user.password):
            raise AccessDeniedError("Invalid credentials")
        return user

    async def _issue_code(self, user: UserModel, purpose: CodePurpose) -> str:
        codes = self.password_reset_codes if purpose == "password_reset" else self.codes
        current = await codes.get_for_user(user.id)
        now = datetime.now(UTC)

        while True:
            code = f"{randbelow(1_000_000):06d}"
            code_hash = self._code_hash(user.id, code, purpose)
            if current is None or not compare_digest(current.code_hash, code_hash):
                break

        await codes.replace(
            user.id,
            code_hash=code_hash,
            expires_at=now + timedelta(minutes=self.code_ttl_minutes),
            created_at=now,
        )
        return code

    async def _send_code(self, email: str, purpose: CodePurpose, code: str) -> None:
        try:
            await self.email_service.send(
                CODE_TITLES[purpose],
                f"Ваш код: {code}. Строк дії (хв): {self.code_ttl_minutes}.",
                email,
            )
        except (SMTPException, OSError, TimeoutError) as exc:
            logger.warning("Email delivery failed for %s (%s)", purpose, type(exc).__name__)

    async def _check_code(self, user_id: int, code: str, purpose: CodePurpose) -> bool:
        codes = self.password_reset_codes if purpose == "password_reset" else self.codes
        entry = await codes.get_for_user(user_id)
        if (
            entry is None
            or entry.attempts >= self.code_max_attempts
            or entry.expires_at <= datetime.now(UTC)
        ):
            return False
        if len(code) == 6 and code.isascii() and code.isdecimal() and compare_digest(
            entry.code_hash, self._code_hash(user_id, code, purpose)
        ):
            return True
        entry.attempts += 1
        return False

    def _code_hash(self, user_id: int, code: str, purpose: CodePurpose) -> str:
        payload = f"{purpose}:{user_id}:{code}".encode()
        return digest(self.code_secret, payload, "sha256").hex()
