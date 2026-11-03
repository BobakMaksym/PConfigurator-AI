from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.configuration import BuildModel
from app.repos.base import BaseRepo


class ConfigurationRepo(BaseRepo):
    model = BuildModel

    async def update(self, id: int, **specs: Any) -> BuildModel | None:
        updated = await super().update(id, **specs)
        if updated is None:
            return None

        stmt = (
            select(BuildModel)
            .options(
                selectinload(BuildModel.cpu),
                selectinload(BuildModel.gpu),
                selectinload(BuildModel.ram),
                selectinload(BuildModel.motherboard),
                selectinload(BuildModel.psu),
                selectinload(BuildModel.ssd),
            )
            .where(BuildModel.id == id)
            .execution_options(populate_existing=True)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
