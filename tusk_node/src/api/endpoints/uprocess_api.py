from fastapi import APIRouter, status, Response
from pydantic import BaseModel
import asyncio, time

from loguru import logger
from typing import Union, Dict, Tuple, List, Mapping

from tusk_node.src.hardware.Conductor import c_Conductor
from models.device_models.device_models_top import Py_Device
from models.api_models.sample_processing_api_models import *

from tusk_node.src.services.macro_service import MacroManager

from tusk_node.src.test_mode_config import test_config


router = APIRouter()
cdtr = c_Conductor()

mm = MacroManager()


@router.post("/register_devices", tags=["register"], status_code=status.HTTP_202_ACCEPTED)
async def register_devices(config_model: Py_Device, resp: Response):
    try:

        if test_config.get_test():
            # await asyncio.sleep(2)
            logger.opt(ansi=True).info(
                test_config.log_prefix
                + "completed <yellow>UPROCESS</yellow> REGISTER_DEVICES"
            )

            mm.set_macro(
                macro_obj=Func_RegisterDevices_API,
                param=config_model,
                coro=asyncio.sleep(2),
            )
        else:
            coro = cdtr.register_devices(config_model)
            mm.set_macro(
                macro_obj=Func_RegisterDevices_API, param=config_model, coro=coro
            )

    except Exception as err:
        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post("/move_fluid", tags=["uprocess"], status_code=status.HTTP_202_ACCEPTED)
async def move_fluid(moveFluidParam: Py_MoveFluid_Param, resp: Response):
    try:

        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix + "accepted <yellow>UPROCESS</yellow> MOVE_FLUID"
            )
            mm.set_macro(
                macro_obj=Func_MoveFluid_API,
                param=moveFluidParam,
                coro=asyncio.sleep(2),
            )
        else:

            coro = cdtr.MoveFluid(
                syringeSelect=moveFluidParam.syringeSelect,
                fluid_typeVol=moveFluidParam.fluid_typeVol,
                output=moveFluidParam.output,
                OC_valve=moveFluidParam.OC_valve,
            )

            # Start tracking macro
            mm.set_macro(macro_obj=Func_MoveFluid_API, param=moveFluidParam, coro=coro)

    except Exception as err:
        mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post("/set_valves", tags=["uprocess"], status_code=status.HTTP_202_ACCEPTED)
async def set_valves(valve_list: Py_SetValves_Param, resp: Response):
    try:

        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix + "accepted <yellow>UPROCESS</yellow> SET_VALVES"
            )
            mm.set_macro(
                macro_obj=Func_SetValves_API, param=valve_list, coro=asyncio.sleep(2)
            )
        else:

            coro = cdtr.valveControl.setAllValves_Alias(valve_list.listTuple)

            # Start tracking macro
            mm.set_macro(macro_obj=Func_SetValves_API, param=valve_list, coro=coro)

    except Exception as err:
        mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post("/set_volume", tags=["uprocess"], status_code=status.HTTP_202_ACCEPTED)
async def set_volume(setVolume_Param: Py_SetVolume_Param, resp: Response):
    try:

        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix + "accepted <yellow>UPROCESS</yellow> SET_VALVES"
            )
            mm.set_macro(
                macro_obj=Func_SetVolume_API,
                param=setVolume_Param,
                coro=asyncio.sleep(2),
            )
        else:

            coro = cdtr.syringeControl.setVolume(
                setVolume_Param.syrSelect, setVolume_Param.targetVol
            )

            mm.set_macro(macro_obj=Func_SetVolume_API, param=setVolume_Param, coro=coro)

    except Exception as err:
        mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post(
    "/set_syringe_flowrate", tags=["uprocess"], status_code=status.HTTP_202_ACCEPTED
)
async def set_syringeFlowrate(param: Py_SetSyringeFlowrate_Param, resp: Response):
    try:

        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix
                + "accepted <yellow>UPROCESS</yellow> SET_SYRINGE_FLOWRATE"
            )
            mm.set_macro(
                macro_obj=Func_SetSyringeFlowrate_API,
                param=param,
                coro=asyncio.sleep(2),
            )
        else:

            coro = cdtr.syringeControl.setFlowrate(param.syrSelect, param.flowrate)

            mm.set_macro(macro_obj=Func_SetSyringeFlowrate_API, param=param, coro=coro)

    except Exception as err:
        mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.post(
    "/set_process_flowrate", tags=["uprocess"], status_code=status.HTTP_202_ACCEPTED
)
async def set_processFlowrate(param: Py_SetProcessFlowrate_Param, resp: Response):
    try:

        if test_config.get_test():
            logger.opt(ansi=True).info(
                test_config.log_prefix
                + "accepted <yellow>UPROCESS</yellow> SET_PROCESS_FLOWRATE"
            )
            mm.set_macro(
                macro_obj=Func_SetProcessFlowrate_API,
                param=param,
                coro=asyncio.sleep(2),
            )
        else:

            coro = cdtr.set_Flowrate(param.flowrate_in, param.flowrate_out)

            mm.set_macro(macro_obj=Func_SetProcessFlowrate_API, param=param, coro=coro)

    except Exception as err:
        mm.state_error(error=err)

        logger.exception(err)
        resp.status_code = status.HTTP_400_BAD_REQUEST


@router.get("/status", tags=["uprocess"])
async def uprocess_status() -> Py_uProcess_Status:
    try:
        if test_config.get_test():
            logger.opt(ansi=True).trace(
                test_config.log_prefix + "completed <yellow>UPROCESS</yellow> STATUS"
            )

            valve = Py_Valve_Status(
                valve_alias="P1",
                online=True,
                type="AV201",
                position="A",
                position_alias="CHIP1",
            )

            manifold = Py_uManifold_Status(
                manifold_alias="MV1",
                enabled=True,
                P1=valve,
                P2=valve,
                P3=valve,
                P4=valve,
            )

            syringe = Py_uSyringe_Status(
                syringe_alias="SP1",
                enabled=True,
                connected_valve="V2",
                current_volume=23.5,
                intake_flowrate=2800,
                outtake_flowrate=500,
            )

            return Py_uProcess_Status(
                uManifold={"MV1": manifold}, uSyringe={"SP1": syringe}
            )
        else:
            return await cdtr.uProcessStatus()
    except Exception as err:
        logger.exception(err)


if __name__ == "__main__":
    testDict = Py_MoveFluid_Param(
        syringeSelect="S1",
        fluid_typeVol={"air": 10},
        output="hi",
        OC_valve=[("A1", "open")],
    )

    logger.success(testDict.model_dump_json())


# @router.get("/test")
# async def test():
#     await main()


# @router.get("/init_conductor")
# async def init_conductor():
#     Conductor.obj.init(protoConfig_2)
