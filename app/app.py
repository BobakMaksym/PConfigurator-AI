from fastapi import FastAPI

from config.settings import settings
from lifespan import lifespan
from routers.healthcheck import router as healthcheck_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    lifespan=lifespan,
)


app.include_router(healthcheck_router)
