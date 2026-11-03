from typing import Any

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession


class BaseRepo:
    model: Any

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, id: int, **specs: Any):
        stmt = select(self.model).where(
            self.model.id == id,
            *(getattr(self.model, field) == value for field, value in specs.items()),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def filter(self, **specs: Any):
        stmt = select(self.model).where(
            *(getattr(self.model, field) == value for field, value in specs.items())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def create(self, **specs: Any):
        stmt = insert(self.model).values(**specs).returning(self.model)
        component = await self.session.execute(stmt)
        return component.scalar_one()

    async def update(self, id: int, **specs: Any):
        stmt = (
            update(self.model)
            .where(self.model.id == id)
            .values(**specs)
            .returning(self.model)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def delete(self, *ids: int) -> int:
        if not ids:
            return 0
        stmt = delete(self.model).where(self.model.id.in_(ids))
        result = await self.session.execute(stmt)
        return result.rowcount
