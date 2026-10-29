from typing import Any, Type

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    CpuModel,
    GpuModel,
    RamModel,
    MotherboardModel,
    PsuModel,
    SsdModel,
)
from app.models.components import BaseComponentModel


class BaseComponentRepo:
    model: Type[BaseComponentModel]

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, id: int):
        result = await self.session.execute(
            select(self.model).where(self.model.id == id)
        )
        return result.scalar_one_or_none()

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

    async def create_bulk(self, components: list[dict[str, Any]]):
        if not components:
            return []
        stmt = insert(self.model)
        result = await self.session.execute(stmt, components)
        return result.rowcount

    async def update_bulk(self, components: list[dict[str, Any]]) -> int:
        if not components:
            return 0
        stmt = update(self.model)
        result = await self.session.execute(stmt, components)
        return result.rowcount


class CpuRepo(BaseComponentRepo):
    model = CpuModel


class GpuRepo(BaseComponentRepo):
    model = GpuModel


class RamRepo(BaseComponentRepo):
    model = RamModel


class MbRepo(BaseComponentRepo):
    model = MotherboardModel


class PsuRepo(BaseComponentRepo):
    model = PsuModel


class SsdRepo(BaseComponentRepo):
    model = SsdModel
