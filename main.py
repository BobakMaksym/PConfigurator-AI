import uvicorn

from app.config.settings import settings

if __name__ == "__main__":
    uvicorn.run(
        app="app.app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True if settings.DEBUG else False,
    )
