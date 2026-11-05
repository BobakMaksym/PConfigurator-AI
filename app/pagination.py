from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import Select


class BasePaginator(BaseModel, ABC):
    """Validated query parameters and SQL pagination strategy."""

    @abstractmethod
    def apply(self, stmt: Select, model: Any) -> Select:
        """Apply pagination, preserving a deterministic ordering."""
        ...


class LimitOffsetPaginator(BasePaginator):
    limit: int = Field(default=50, gt=0, le=100)
    offset: int = Field(default=0, ge=0)

    def apply(self, stmt: Select, model: Any) -> Select:
        return stmt.order_by(model.id).limit(self.limit).offset(self.offset)


class PagePaginator(BasePaginator):
    page: int = Field(default=1, gt=0)
    per_page: int = Field(default=50, gt=0, le=100)

    def apply(self, stmt: Select, model: Any) -> Select:
        return (
            stmt.order_by(model.id)
            .limit(self.per_page)
            .offset((self.page - 1) * self.per_page)
        )
