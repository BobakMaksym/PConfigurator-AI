from fastapi import FastAPI

from app.config.settings import settings
from app.lifespan import lifespan
from app.routers.auth import router as auth_router, users_router
from app.routers.healthcheck import router as healthcheck_router
from app.routers.configuration import router as configuration_router
from app.routers.components import router as components_router
from app.routers.pc_chat import router as pc_chat_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    lifespan=lifespan,
)


app.include_router(healthcheck_router)
app.include_router(configuration_router)
app.include_router(components_router)
app.include_router(pc_chat_router)
app.include_router(auth_router)
app.include_router(users_router)

if settings.DEBUG:
    from app.routers.ai_tools_test import router as ai_tools_test_router

    app.include_router(ai_tools_test_router)
