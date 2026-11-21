from asyncio import CancelledError, create_task
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
import httpx

from app.config.settings import settings
from app.services.session_cleanup import clean_expired_sessions


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(base_url=settings.ELASTICSEARCH_URL, timeout=10.0) as client:
        app.state.elasticsearch_client = client
        cleanup = create_task(clean_expired_sessions()) if settings.AUTH_ORIGIN else None
        try:
            yield
        finally:
            if cleanup is not None:
                cleanup.cancel()
                with suppress(CancelledError):
                    await cleanup
