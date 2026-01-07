from fastapi import APIRouter
from typing import List, Literal
from loguru import logger

from tusk_scheduler.src.services.tusk_service import TuskManager
from models.api_models.api_model_top import top_Register_Dict, top_Status_Dict
from tusk_scheduler.src.services.scheduler_logger_service import LOG_LEVELS

tm = TuskManager()

router = APIRouter()


@router.get("/system_config_file")
async def system_config_file():
    try:
        return await tm.get_system_config_file_name()
    except Exception as err:
        msg = str(type(err)) + "\t" + str(err)
        logger.error(msg)
        return str(err)


@router.post("/load_system_settings")
async def load_system_settings(file_name: str, localhost: bool = False):
    try:
        await tm.load_system_config(file_name=file_name, localhost=localhost)
        await tm.load_module_macros()
    except Exception as err:
        msg = str(type(err)) + "\t" + str(err)
        logger.exception(msg)
        return str(err)


@router.post("/register_devices")
async def register_devices():
    try:
        await tm.register_module_devices(
            register_dict=top_Register_Dict, status_dict=top_Status_Dict
        )
    except Exception as err:
        msg = str(type(err)) + "\t" + str(err)
        logger.error(msg)
        return str(err)


@router.post("/run_module_macro")
async def run_module_macro(module_id: int, macro_num: str):
    try:
        await tm.sm.get_session(module_id=module_id).schedule_macro_task(
            macro_num=macro_num
        )
    except Exception as err:
        logger.exception(err)
        return str(err)


@router.post("/clear_macro_error")
async def clear_module_macro_error(module_id: int) -> str:
    try:
        err = await tm.sm.get_session(module_id=module_id).clear_macro_err()
    except Exception as err:
        logger.exception(err)
        return str(err)


@router.post("/pause_module_macro")
async def pause_module_macro(module_id: int):
    try:
        await tm.sm.get_session(module_id=module_id).pause_macro_task()
    except Exception as err:
        logger.exception(err)
        return str(err)


@router.post("/resume_module_macro")
async def resume_module_macro(module_id: int):
    try:
        await tm.sm.get_session(module_id=module_id).resume_macro_task()
    except Exception as err:
        logger.exception(err)


@router.post("/clear_module_macro")
async def clear_module_macro(module_id: int):
    try:
        await tm.sm.get_session(module_id=module_id).clear_macro_task()
    except Exception as err:
        logger.exception(err)


@router.get("/status")
async def get_status():
    return tm.sm.get_session_status()


@router.post("/logger/set_level")
async def set_level(module_id: int, level: LOG_LEVELS):
    try:
        await tm.sm.get_session(module_id=module_id).a_set_logger_level(level=level)
    except Exception as err:
        msg = str(type(err)) + "\t" + str(err)
        logger.error(msg)
        return str(err)


@router.post("/logger/set_level_all")
async def set_level(level: LOG_LEVELS):
    try:
        for module_id in tm.sm._sessions.keys():
            await tm.sm.get_session(module_id=module_id).a_set_logger_level(level=level)
    except Exception as err:
        msg = str(type(err)) + "\t" + str(err)
        logger.error(msg)
        return str(err)
