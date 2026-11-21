import logging
from asyncio import sleep
from datetime import UTC, datetime

from sqlalchemy.exc import SQLAlchemyError

from app.config.settings import settings
from app.database import SessionFactory
from app.repos.session import SessionRepo

logger = logging.getLogger(__name__)


async def clean_expired_sessions() -> None:
    while True:
        try:
            async with SessionFactory.begin() as session:
                await SessionRepo(session).delete_expired(datetime.now(UTC))
        except SQLAlchemyError:
            logger.warning("Could not clean up expired authentication sessions")
        await sleep(settings.AUTH_SESSION_CLEANUP_INTERVAL_SECONDS)
