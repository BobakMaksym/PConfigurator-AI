from datetime import UTC, datetime, timedelta
from hashlib import pbkdf2_hmac
from hmac import compare_digest, digest
from secrets import randbelow, token_bytes
from typing import Literal

from sqlalchemy.orm.exc import NoResultFound

from app.config.settings import Settings
from app.exception import AccessDeniedError, NotFoundError
from app.models import UserModel
from app.repos.user import EmailVerificationCodeRepo, PasswordResetCodeRepo, UserRepo
from app.schemas.user import UserProfileUpdate, UserRead, UserRegister
from app.services.email import EmailService

CodePurpose = Literal["registration", "deletion", "password_reset"]
CODE_TTL = timedelta(minutes=5)
MAX_ATTEMPTS = 5
CODE_TITLES: dict[CodePurpose, str] = {
    "registration": "Підтвердження реєстрації",
    "deletion": "Підтвердження видалення акаунта",
    "password_reset": "Скидання пароля",
}


def hash_password(password: str) -> str:
    salt = token_bytes(16)
    iterations = 600_000
    hashed = pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${hashed.hex()}"


class UserService:
    def __init__(
        self,
        users: UserRepo,
        codes: EmailVerificationCodeRepo,
        password_reset_codes: PasswordResetCodeRepo,
        email_service: EmailService,
        settings: Settings,
    ) -> None:
        self.session = users.session
        self.users = users
        self.codes = codes
        self.password_reset_codes = password_reset_codes
        self.email_service = email_service
        self.code_secret = settings.USER_CODE_SECRET.get_secret_value()

    async def get(self, user_id: int) -> UserRead:
        try:
            user = await self.users.get_by_id(user_id)
        except NoResultFound as exc:
            raise NotFoundError(f"User id={user_id} not found") from exc
        return UserRead.model_validate(user)

    async def register(self, data: UserRegister) -> UserRead:
        password_hash = hash_password(data.password.get_secret_value())
        async with self.session.begin_nested():
            user = await self.users.create(
                username=data.username,
                email=data.email,
                password=password_hash,
                first_name=data.first_name,
                last_name=data.last_name,
            )
            await self._issue_code(user, "registration")
        return UserRead.model_validate(user)

    async def resend_registration_code(self, user_id: int) -> None:
        async with self.session.begin_nested():
            user = await self._require_user(user_id, active=False)
            await self._issue_code(user, "registration")

    async def confirm_registration(self, user_id: int, code: str) -> bool:
        user = await self._require_user(user_id, active=False)
        if not await self._check_code(user_id, code, "registration"):
            return False
        user.active = True
        await self.codes.remove_for_user(user_id)
        return True

    async def update_profile(self, user_id: int, profile: UserProfileUpdate) -> UserRead:
        user = await self._require_user(user_id, active=True)
        changes = profile.model_dump(exclude_unset=True)
        if changes:
            user = await self.users.update(user_id, **changes)
        return UserRead.model_validate(user)

    async def request_deletion(self, user_id: int) -> None:
        async with self.session.begin_nested():
            user = await self._require_user(user_id, active=True)
            await self._issue_code(user, "deletion")

    async def confirm_deletion(self, user_id: int, code: str) -> bool:
        await self._require_user(user_id, active=True)
        if not await self._check_code(user_id, code, "deletion"):
            return False
        await self.users.delete(user_id)
        return True

    async def request_password_reset(self, user_id: int) -> None:
        async with self.session.begin_nested():
            user = await self._require_user(user_id, active=True)
            await self._issue_code(user, "password_reset")

    async def confirm_password_reset(
        self, user_id: int, code: str, new_password: str
    ) -> bool:
        if not new_password:
            raise ValueError("Password must not be empty")
        async with self.session.begin_nested():
            user = await self._require_user(user_id, active=True)
            if not await self._check_code(user_id, code, "password_reset"):
                return False
            user.password = hash_password(new_password)
            await self.password_reset_codes.remove_for_user(user_id)
        return True

    async def _require_user(self, user_id: int, *, active: bool) -> UserModel:
        user = await self.users.get_for_update(user_id)
        if user is None:
            raise NotFoundError(f"User id={user_id} not found")
        if user.active != active:
            raise AccessDeniedError("Account state does not allow this operation")
        return user

    async def _issue_code(self, user: UserModel, purpose: CodePurpose) -> None:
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
            expires_at=now + CODE_TTL,
            created_at=now,
        )
        await self.email_service.send(
            CODE_TITLES[purpose], f"Ваш код: {code}. Він діє 5 хвилин.", user.email
        )

    async def _check_code(self, user_id: int, code: str, purpose: CodePurpose) -> bool:
        codes = self.password_reset_codes if purpose == "password_reset" else self.codes
        entry = await codes.get_for_user(user_id)
        if (
            entry is None
            or entry.attempts >= MAX_ATTEMPTS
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
