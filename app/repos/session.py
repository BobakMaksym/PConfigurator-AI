from datetime import datetime

from sqlalchemy import delete, select

from app.models.sessions import RefreshTokenModel, RefreshTokenStatus, SessionModel
from app.repos.base import BaseRepo


class SessionRepo(BaseRepo):
    model = SessionModel

    async def get_for_update(self, session_id: int) -> SessionModel | None:
        return await self.session.get(
            SessionModel, session_id, with_for_update=True, populate_existing=True
        )

    async def for_user_for_update(self, user_id: int) -> list[SessionModel]:
        stmt = (
            select(SessionModel)
            .where(SessionModel.user_id == user_id)
            .order_by(SessionModel.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return list((await self.session.scalars(stmt)).all())

    async def delete_expired(self, now: datetime) -> None:
        expired = (
            select(SessionModel.id)
            .where(SessionModel.expires_at <= now)
            .with_for_update(skip_locked=True)
        )
        await self.session.execute(
            delete(SessionModel).where(SessionModel.id.in_(expired))
        )


class RefreshTokenRepo(BaseRepo):
    model = RefreshTokenModel

    async def locate_session(self, token_hash: str) -> int | None:
        return await self.session.scalar(
            select(RefreshTokenModel.session_id).where(
                RefreshTokenModel.token_hash == token_hash
            )
        )

    async def get_by_hash(self, token_hash: str) -> RefreshTokenModel | None:
        return await self.session.scalar(
            select(RefreshTokenModel)
            .where(RefreshTokenModel.token_hash == token_hash)
            .execution_options(populate_existing=True)
        )

    async def remove_active(self, *session_ids: int) -> None:
        if session_ids:
            await self.session.execute(
                delete(RefreshTokenModel).where(
                    RefreshTokenModel.session_id.in_(session_ids),
                    RefreshTokenModel.status == RefreshTokenStatus.active,
                )
            )
