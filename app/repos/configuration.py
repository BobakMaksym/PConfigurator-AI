from collections.abc import Sequence
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload

from app.models.configuration import BuildModel
from app.repos.base import BaseRepo


class ConfigurationRepo(BaseRepo):
    model = BuildModel

    def _with_components(self, stmt):
        return stmt.options(
            selectinload(BuildModel.cpu),
            selectinload(BuildModel.gpu),
            selectinload(BuildModel.ram),
            selectinload(BuildModel.motherboard),
            selectinload(BuildModel.psu),
            selectinload(BuildModel.ssd),
            selectinload(BuildModel.case),
            selectinload(BuildModel.cpu_cooler),
            selectinload(BuildModel.case_fan),
        )

    async def get_by_id(self, id: int, **specs: Any) -> BuildModel | None:
        stmt = select(BuildModel).where(
            BuildModel.id == id,
            *(getattr(BuildModel, field) == value for field, value in specs.items()),
        )
        result = await self.session.execute(self._with_components(stmt))
        return result.scalar_one_or_none()

    async def list_owned(self, user_id: int) -> Sequence[BuildModel]:
        stmt = self._with_components(
            select(BuildModel)
            .where(BuildModel.user_id == user_id)
            .order_by(BuildModel.id.desc())
        )
        result = await self.session.scalars(self.paginator.apply(stmt, BuildModel))
        return result.all()

    async def delete_owned(self, id: int, user_id: int) -> int:
        stmt = delete(BuildModel).where(BuildModel.id == id, BuildModel.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.rowcount

    async def update(self, id: int, **specs: Any) -> BuildModel | None:
        updated = await super().update(id, **specs)
        if updated is None:
            return None

        stmt = self._with_components(
            select(BuildModel)
            .where(BuildModel.id == id)
            .execution_options(populate_existing=True)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
