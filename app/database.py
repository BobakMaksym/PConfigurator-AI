from collections.abc import AsyncGenerator, Callable
from enum import StrEnum
from functools import lru_cache


from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)

from app.config.settings import settings


class IsoLvlEnum(StrEnum):
    READ_COMMITTED = "READ COMMITTED"
    REPEATABLE_READ = "REPEATABLE READ"
    SERIALIZABLE = "SERIALIZABLE"


# Without caching, each get_session() call creates a different function
@lru_cache(maxsize=len(IsoLvlEnum))
def get_session(
    isolation_level: IsoLvlEnum = IsoLvlEnum.READ_COMMITTED,
) -> Callable[[], AsyncGenerator[AsyncSession, None]]:

    async def dependency() -> AsyncGenerator[AsyncSession, None]:
        async with SessionFactory.begin() as session:
            await session.connection(
                execution_options={"isolation_level": isolation_level}
            )
            yield session

    return dependency


engine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)
