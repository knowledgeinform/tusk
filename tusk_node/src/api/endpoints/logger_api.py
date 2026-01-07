from fastapi import APIRouter
from loguru import logger


from tusk_node.src.services.logging_service import logging_manager, LOG_LEVELS


router = APIRouter()


@router.get("/get_level")
async def get_level():
    return logging_manager.get_level()


@router.post("/set_level")
async def set_level(level: LOG_LEVELS):
    logging_manager.set_level(level=str(level))


@router.post("/get_buffer")
async def dump_buffer():
    return await logging_manager.a_dump()


@router.get("/test")
async def test():
    logger.trace("TRACE")
    logger.debug("DEBUG")
    logger.info("INFO")
    logger.success("SUCCESS")
    logger.warning("WARNING")
    logger.error("ERROR")
    logger.critical("CRITICAL")
