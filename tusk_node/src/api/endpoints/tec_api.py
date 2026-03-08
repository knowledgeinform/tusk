from fastapi import APIRouter, status, Response
from pydantic import BaseModel
import asyncio, time
import os, sys
from loguru import logger
from typing import Union, Dict, Tuple, List, Mapping

from tusk_node.src.hardware.tecManager import tecManager
from models.device_models.device_models_top import Py_Device
from models.api_models.tec_api_models import *
from tusk_node.src.services.macro_service import MacroManager

from tusk_node.src.test_mode_config import test_config


router = APIRouter()
tecm = tecManager()
mm = MacroManager()


@router.post(
    "/register_devices", tags=["register"], status_code=status.HTTP_202_ACCEPTED
)
async def register_TEC(config_model: Py_Device, resp: Response):
    local_tecm = tecm
    try:
        if test_config.get_test():
            # await asyncio.sleep(2)
            logger.opt(ansi=True).info(
                test_config.log_prefix
                + "completed <yellow>TEC</yellow> REGISTER_DEVICES"
            )

            mm.set_macro(
                macro_obj=Func_RegisterTEC_API,
                param=config_model,
                coro=asyncio.sleep(2),
            )

        else:
            coro = local_tecm.register_devices(config_file=config_model)

            mm.set_macro(macro_obj=Func_RegisterTEC_API, param=config_model, coro=coro)

    except Exception as err:
        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.get("/status", tags=["TEC"])
async def TEC_status(resp: Response) -> Dict[str, Py_TEC_Status]:
    local_tecm = tecm
    try:
        if test_config.get_test():
            logger.opt(ansi=True).trace(
                test_config.log_prefix + "completed <yellow>TEC</yellow> STATUS"
            )
            return {
                "TC1": Py_TEC_Status(
                    com_port="COM1",
                    serial_num="ABCDEFG",
                    enabled=False,
                    current_temp=1,
                    # target_temp=100,
                    loop_status=2,
                    temp_ramp_rate=3,
                )
            }
        else:
            return local_tecm.statusTEC()
    except Exception as err:
        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post(
    "/set_temperature_profile", tags=["TEC"], status_code=status.HTTP_202_ACCEPTED
)
async def set_temperature_profile(
    temp_profile_param: Py_SetTempProfile_Param, resp: Response
):
    local_tecm = tecm
    local_mm = mm

    try:
        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix
                + "accepted <yellow>TEC</yellow> SET_TEMPERATURE_PROFILE"
            )
            mm.set_macro(
                macro_obj=Func_SetTempProfile_API,
                param=temp_profile_param,
                coro=asyncio.sleep(2),
            )
        else:
            coro = local_tecm.setTempProfile(
                alias=temp_profile_param.alias, ramp_rate=temp_profile_param.ramp_rate
            )

            local_mm.set_macro(
                macro_obj=Func_SetTempProfile_API, param=temp_profile_param, coro=coro
            )

    except Exception as err:
        local_mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post(
    "/set_temperature_hold", tags=["TEC"], status_code=status.HTTP_202_ACCEPTED
)
async def set_temperature_hold(temp_hold_param: Py_SetTempHold_Param, resp: Response):
    local_tecm = tecm
    local_mm = mm
    try:
        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix
                + "accepted <yellow>TEC</yellow> SET_TEMPERATURE_HOLD"
            )
            mm.set_macro(
                macro_obj=Func_SetTempHold_API,
                param=temp_hold_param,
                coro=asyncio.sleep(2),
            )
        else:
            coro = local_tecm.setTempHold(
                alias=temp_hold_param.alias,
                target_temp=temp_hold_param.target_temp,
                hold_time=temp_hold_param.hold_time,
                overshoot_temp=temp_hold_param.overshoot_temp,
                overshoot_delay=temp_hold_param.overshoot_delay
            )

            local_mm.set_macro(
                macro_obj=Func_SetTempHold_API, param=temp_hold_param, coro=coro
            )

    except Exception as err:
        local_mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post("/toggle_TEC", tags=["TEC"], status_code=status.HTTP_202_ACCEPTED)
async def toggle_TEC(toggle_TEC_param: Py_Toggle_TEC_Param, resp: Response):
    local_tecm = tecm
    local_mm = mm
    try:
        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix + "accepted <yellow>TEC</yellow> TOGGLE_TEC"
            )
            mm.set_macro(
                macro_obj=Func_Toggle_TEC_API,
                param=toggle_TEC_param,
                coro=asyncio.sleep(2),
            )
        else:
            if toggle_TEC_param.enable is True:
                coro = local_tecm.enableTEC(alias=toggle_TEC_param.alias)
            elif toggle_TEC_param.enable is False:
                coro = local_tecm.disableTEC(alias=toggle_TEC_param.alias)

            local_mm.set_macro(
                macro_obj=Func_Toggle_TEC_API, param=toggle_TEC_param, coro=coro
            )

    except Exception as err:
        local_mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST

@router.post("/toggle_fan", tags=["TEC"], status_code=status.HTTP_202_ACCEPTED)
async def toggle_fan(toggle_fan_param: Py_Toggle_Fan_Param, resp: Response):
    local_tecm = tecm
    local_mm = mm

    try:
        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix + "accepted <yellow>TEC</yellow> TOGGLE_FAN"
            )
            mm.set_macro(
                macro_obj=Func_Toggle_Fan_API,
                param=toggle_fan_param,
                coro=asyncio.sleep(2),
            )
        else:
            coro = local_tecm.setFanEnable(
                alias=toggle_fan_param.alias,
                channel=toggle_fan_param.channel,
                enable=toggle_fan_param.enable,
            )

            local_mm.set_macro(
                macro_obj=Func_Toggle_Fan_API,
                param=toggle_fan_param,
                coro=coro,
            )

    except Exception as err:
        local_mm.state_error(error=err)
        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST
