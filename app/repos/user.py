from typing import Any, Type

from sqlalchemy import delete, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import UserModel
from app.repos.base import BaseRepo


class UserRepo(BaseRepo):
    model: Type[UserModel] = UserModel
