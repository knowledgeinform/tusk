from fastapi import APIRouter

from tusk_scheduler.src.services.scheduler_logger_service import (
    scheduler_logger_manager,
    LOG_LEVELS,
)

router = APIRouter()


@router.post("/set_levels")
async def set_levels(main_level: LOG_LEVELS, node_level: LOG_LEVELS):
    scheduler_logger_manager.set_levels(main_level=main_level, node_level=node_level)
