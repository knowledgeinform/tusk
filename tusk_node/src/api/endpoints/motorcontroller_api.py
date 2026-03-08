from fastapi import APIRouter, status, Response
import asyncio
from loguru import logger
from typing import Optional, Dict

from tusk_node.src.hardware.motor_controller_manager import MotorControllerManager
from models.device_models.device_models_top import Py_Device
import models.api_models.motor_controller_api_models as mc_api
from tusk_node.src.services.macro_service import MacroManager

from tusk_node.src.test_mode_config import test_config


router = APIRouter()
mcm = MotorControllerManager()
mm = MacroManager()


@router.post(
    "/register_devices", tags=["register"], status_code=status.HTTP_202_ACCEPTED
)
async def register_mc(config_model: Py_Device, resp: Response):
    try:
        if test_config.get_test():
            # await asyncio.sleep(2)
            logger.opt(ansi=True).info(
                test_config.log_prefix
                + "completed <yellow>MOTOR_CONTROLLER</yellow> REGISTER_DEVICES"
            )

            mm.set_macro(
                macro_obj=mc_api.Func_RegisterMotorController_API,
                param=config_model,
                coro=asyncio.sleep(2),
            )
        else:
            coro = mcm.a_register_devices(config=config_model)
            mm.set_macro(
                macro_obj=mc_api.Func_RegisterMotorController_API,
                param=config_model,
                coro=coro,
            )

    except Exception as err:
        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.get("/status", tags=["MOTORCONTROLLER"])
async def mc_status(
    resp: Response,
) -> Optional[Dict[str, mc_api.Py_MotorController_Status]]:
    try:
        if test_config.get_test():
            logger.opt(ansi=True).trace(
                test_config.log_prefix
                + "completed <yellow>MOTORCONTROLLER</yellow> STATUS"
            )
            return {
                "MC1": mc_api.Py_MotorController_Status(
                    serial_num="123456",
                    fault=False,
                    moving=True,
                    open_pos=1250,
                    close_pos=5000,
                    curr_pos=3000,
                    motor_close=False,
                )
            }
        else:
            s = await mcm.a_get_status_all()
            # logger.info(s)
            return s
    except Exception as err:
        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post("/home", tags=["MOTORCONTROLLER"], status_code=status.HTTP_202_ACCEPTED)
async def motorcontroller_home(param: mc_api.Py_MotorController_Home, resp: Response):
    local_mm = mm

    try:
        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix
                + "accepted <yellow>MOTORCONTROLLER</yellow> HOME"
            )
            mm.set_macro(
                macro_obj=mc_api.Func_MotorController_Home_API,
                param=param,
                coro=asyncio.sleep(2),
            )
        else:
            coro = mcm.a_api_motor_home(alias=param.alias)
            local_mm.set_macro(
                macro_obj=mc_api.Func_MotorController_Home_API, param=param, coro=coro
            )

    except Exception as err:
        local_mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post(
    "/absolute", tags=["MOTORCONTROLLER"], status_code=status.HTTP_202_ACCEPTED
)
async def motorcontroller_absolute(
    param: mc_api.Py_MotorController_Absolute, resp: Response
):
    local_mm = mm

    try:
        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix
                + "accepted <yellow>MOTORCONTROLLER</yellow> ABSOLUTE"
            )
            mm.set_macro(
                macro_obj=mc_api.Func_MotorController_Absolute_API,
                param=param,
                coro=asyncio.sleep(2),
            )
        else:
            coro = mcm.a_api_motor_absolute(
                alias=param.alias, position=param.position, speed=param.speed
            )
            local_mm.set_macro(
                macro_obj=mc_api.Func_MotorController_Absolute_API,
                param=param,
                coro=coro,
            )

    except Exception as err:
        local_mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post(
    "/motor_close", tags=["MOTORCONTROLLER"], status_code=status.HTTP_202_ACCEPTED
)
async def motorcontroller_motor_close(
    param: mc_api.Py_MotorController_MotorClose, resp: Response
):
    local_mm = mm

    try:
        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix
                + f"accepted <yellow>MOTORCONTROLLER</yellow> MOTOR_CLOSE: {param.alias}, {param.close}"
            )
            mm.set_macro(
                macro_obj=mc_api.Func_MotorController_MotorClose_API,
                param=param,
                coro=asyncio.sleep(2),
            )
        else:
            coro = mcm.a_api_motor_close(alias=param.alias, close=param.close)
            local_mm.set_macro(
                macro_obj=mc_api.Func_MotorController_MotorClose_API,
                param=param,
                coro=coro,
            )

    except Exception as err:
        local_mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST
