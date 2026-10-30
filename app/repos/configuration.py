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
from app.models.configuration import BuildModel
from app.repos.base import BaseRepo


class ConfigurationRepo(BaseRepo):
    model: Type[BuildModel]
