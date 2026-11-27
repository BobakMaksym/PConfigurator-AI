from sqlalchemy.ext.asyncio import AsyncSession

from app.repos.configuration import ConfigurationRepo
from app.services.chat import ChatSessionService
from app.services.configuration import ConfigurationService


async def create_configuration_with_chat(db: AsyncSession, *, user_id: int) -> int:
    configurations = ConfigurationService(ConfigurationRepo(db))
    config_id = await configurations.create(user_id=user_id)
    await ChatSessionService.create(db, configuration_id=config_id, user_id=user_id)
    return config_id


async def delete_configuration_with_chat(
    db: AsyncSession, *, config_id: int, user_id: int
) -> None:
    configurations = ConfigurationService(ConfigurationRepo(db))
    # Agent turns can update the configuration before locking the chat.
    await configurations.lock_for_delete(id=config_id, user_id=user_id)
    await ChatSessionService.delete(db, configuration_id=config_id)
    await configurations.delete(id=config_id, user_id=user_id)
