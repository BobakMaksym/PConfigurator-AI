from contextlib import asynccontextmanager

from fastapi import FastAPI
import httpx

from app.config.settings import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(base_url=settings.ELASTICSEARCH_URL, timeout=10.0) as client:
        app.state.elasticsearch_client = client
        yield
