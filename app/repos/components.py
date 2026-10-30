from typing import Any, Type

from sqlalchemy import delete, insert, select, update

from app.models import (
    CpuModel,
    GpuModel,
    RamModel,
    MotherboardModel,
    PsuModel,
    SsdModel,
)
from app.models.components import BaseComponentModel

from app.repos.base import BaseRepo


class BaseComponentRepo(BaseRepo):
    model: Type[BaseComponentModel]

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
