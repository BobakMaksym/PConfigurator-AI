import logging
from asyncio import sleep
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import SQLAlchemyError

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
        await sleep(timedelta(days=1).total_seconds())
