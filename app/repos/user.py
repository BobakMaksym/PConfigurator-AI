from datetime import datetime

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert

from app.models import EmailVerificationCodeModel, PasswordResetCodeModel, UserModel
from app.models.users import UserCodeModel
from app.repos.base import BaseRepo


class UserRepo(BaseRepo):
    model = UserModel

    async def update_active_profile(
        self, user_id: int, **changes: str | None
    ) -> UserModel | None:
        stmt = (
            update(UserModel)
            .where(UserModel.id == user_id, UserModel.active.is_(True))
            .values(**changes)
            .returning(UserModel)
        )
        return await self.session.scalar(stmt)

    async def get_by_email(
        self, email: str, *, for_update: bool = False
    ) -> UserModel | None:
        stmt = select(UserModel).where(UserModel.email == email)
        if for_update:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        return await self.session.scalar(stmt)

    async def get_for_update(self, user_id: int) -> UserModel | None:
        stmt = (
            select(UserModel)
            .where(UserModel.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(stmt)


class UserCodeRepo(BaseRepo):
    model: type[UserCodeModel]

    async def replace(
        self,
        user_id: int,
        *,
        code_hash: str,
        expires_at: datetime,
        created_at: datetime,
    ) -> None:
        values = {
            "code_hash": code_hash,
            "expires_at": expires_at,
            "created_at": created_at,
            "attempts": 0,
        }
        stmt = insert(self.model).values(user_id=user_id, **values)
        await self.session.execute(
            stmt.on_conflict_do_update(index_elements=[self.model.user_id], set_=values)
        )

    async def get_for_user(self, user_id: int) -> UserCodeModel | None:
        return await self.session.get(
            self.model, user_id, populate_existing=True, with_for_update=True
        )

    async def remove_for_user(self, user_id: int) -> None:
        await self.session.execute(
            delete(self.model).where(self.model.user_id == user_id)
        )


class EmailVerificationCodeRepo(UserCodeRepo):
    model = EmailVerificationCodeModel


class PasswordResetCodeRepo(UserCodeRepo):
    model = PasswordResetCodeModel
