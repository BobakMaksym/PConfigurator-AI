from typing import Any, Type

from sqlalchemy import delete, select, update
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
        return await self.session.get(self.model, id)

    async def filter(self, **specs: dict[str, Any]):
        query = select(self.model).where(**specs)
        return query

    async def create(self, flush: bool = False, **specs: dict[str, Any]):
        component = self.model(**specs)
        self.session.add(component)
        if flush:
            await self.session.flush()
        return component

    async def update(self, id: int, **specs: dict[str, Any]):
        return await self.session.scalar(
            update(self.model)
            .where(self.model.id == id)
            .values(**specs)
            .returning(self.model)
        )

    async def delete(self, *ids: int) -> int:
        if not ids:
            return 0
        stmt = delete(self.model).where(self.model.id.in_(ids))
        result = await self.session.execute(stmt)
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
