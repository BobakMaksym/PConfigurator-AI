from typing import Any, Type

from fastapi_filter.contrib.sqlalchemy import Filter
from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.pagination import BasePaginator, LimitOffsetPaginator


class BaseRepo:
    model: Any
    filter_class: type[Filter] | None = None

    def __init__(
        self,
        session: AsyncSession,
        paginator: Type[BasePaginator] = LimitOffsetPaginator,
    ):
        self.session = session
        self.paginator = paginator()

    async def get_paginated_results(
        self,
        filters: Filter | None = None,
    ):
        stmt = select(self.model)
        if filters is not None:
            stmt = filters.sort(filters.filter(stmt))
        stmt = self.paginator.apply(stmt, self.model)
        result = await self.session.execute(stmt)
        return result.scalars().all()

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
