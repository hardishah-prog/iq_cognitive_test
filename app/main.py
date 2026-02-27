import logging

from fastapi import FastAPI
from pythonjsonlogger import jsonlogger

from app.config import get_settings
from app.routers.health_router import router as health_router
from app.routers.test_router import router as test_router


def configure_logging() -> None:
    settings = get_settings()
    handler = logging.StreamHandler()
    formatter = jsonlogger.JsonFormatter('%(asctime)s %(levelname)s %(name)s %(message)s')
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(settings.log_level.upper())


configure_logging()
settings = get_settings()
app = FastAPI(title=settings.app_name)

app.include_router(test_router)
app.include_router(health_router)
