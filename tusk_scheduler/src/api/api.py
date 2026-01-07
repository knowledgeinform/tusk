from fastapi import APIRouter

from tusk_scheduler.src.api.endpoints import (
    config_api,
    session_api,
    scheduler_logger_api,
)

api_router = APIRouter()

api_router.include_router(config_api.router, prefix="/config", tags=["config"])
api_router.include_router(session_api.router, prefix="/session", tags=["session"])
api_router.include_router(
    scheduler_logger_api.router, prefix="/logger", tags=["logger"]
)
