from fastapi import FastAPI

from app.config.settings import settings
from app.lifespan import lifespan
from app.routers.healthcheck import router as healthcheck_router
from app.routers.configuration import router as configuration_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    lifespan=lifespan,
)


app.include_router(healthcheck_router)
app.include_router(configuration_router)
