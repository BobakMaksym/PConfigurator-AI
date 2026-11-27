from sqlalchemy.ext.asyncio import AsyncSession

from app.repos.configuration import ConfigurationRepo
from app.services.chat import ChatSessionService
from app.services.configuration import ConfigurationService


async def create_configuration_with_chat(db: AsyncSession, *, user_id: int) -> int:
    configurations = ConfigurationService(ConfigurationRepo(db))
    config_id = await configurations.create(user_id=user_id)
    await ChatSessionService.create(db, configuration_id=config_id)
    return config_id
