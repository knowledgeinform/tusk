from typing import Dict, Optional
from loguru import logger
import asyncio

from models.device_models.device_models_top import Py_Device
from models.device_models.motor_controller_models import Py_MotorController
from models.api_models.motor_controller_api_models import Py_MotorController_Status
from tusk_node.src.hardware.motor_controller_driver import MotorControllerDriver
from local_lib.utils.serial_manager import SerialClientManager
from local_lib.utils.task_tracking import TaskManager


class MotorControllerAliasError(Exception): ...


class MotorControllerManager:
    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(MotorControllerManager, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:
        if not hasattr(self, "initialized"):
            self._scm = SerialClientManager()
            self._mc_dict: Dict[str, MotorControllerDriver] = {}
            self._mc_models: Dict[str, Py_MotorController] = {}
            self._status: Dict[str, Py_MotorController_Status] = {}

            self._logger_context = f"MotorControllerManager | "
            self._tm = TaskManager(name="motor_controller")

            self.initialized = True

    async def a_get_status(self, alias: str):
        try:
            device = self._mc_dict[alias]
            model = self._mc_models[alias]
            close = device.get_curr_pos() == model.closed_position
            m = Py_MotorController_Status(
                serial_num=self._mc_models[alias].usb_interface.serial_number,
                fault=device.get_fault(),
                moving=device.get_moving(),
                open_pos=model.open_position,
                close_pos=model.closed_position,
                curr_pos=device.get_curr_pos(),
                motor_close=close,
            )

            self._status[alias] = m
        except asyncio.CancelledError as err:
            raise err
        except Exception as err:
            logger.exception(err)

    async def a_get_status_all(self):
        for key in self._mc_dict.keys():
            await self.a_get_status(alias=key)
        return self._status

    async def _a_register_mc(self, alias: str, model: Py_MotorController):
        mc: MotorControllerDriver
        if alias in self._mc_dict.keys():
            raise MotorControllerAliasError(
                self._logger_context + f"Alias: {alias} is not unique!"
            )
        else:
            client = await self._scm.a_add(
                serial_num=model.usb_interface.serial_number, baudrate=115200
            )
            mc = MotorControllerDriver(alias=alias, client=client)
            self._mc_dict[alias] = mc
            self._mc_models[alias] = model
        
            await mc.a_init()

    async def a_register_devices(self, config: Py_Device):
        d = config.motorcontroller
        try:
            if d is not None:
                if len(self._mc_dict.keys()) == 0:
                    logger.info(
                        f"{self._logger_context} Registering MotorController devices!"
                    )

                    for alias, model in d.items():
                        try:
                            await self._a_register_mc(alias=alias, model=model)
                        except Exception as err:
                            logger.exception(
                                f"{self._logger_context} Exception registering {alias}:\n{err}"
                            )

                else:
                    logger.warning(
                        f"{self._logger_context} MotorController devices already registered. Clearing all devices."
                    )

                    await self.a_clear_devices()
                    await asyncio.sleep(0.1)
                    await self.a_register_devices(config=config)
        except Exception as err:
            logger.exception(err)

    async def a_clear_devices(self):
        for alias, device in self._mc_dict.items():
            await device.a_close()
            await self._scm.a_dec(
                serial_num=self._mc_models[alias].usb_interface.serial_number
            )

        self._mc_dict.clear()
        self._mc_models.clear()
        self._status.clear()

        await self._tm.cancel_all_tasks()

    async def a_api_motor_home(self, alias: str):
        if alias not in self._mc_dict.keys():
            logger.error(self._logger_context + f"Alias: {alias} does not exist!")
        else:
            device = self._mc_dict[alias]
            await device.a_cmd_home()

    async def a_api_motor_absolute(
        self, alias: str, position: int, speed: Optional[int] = None
    ):
        if alias not in self._mc_dict.keys():
            logger.error(self._logger_context + f"Alias: {alias} does not exist!")
        else:
            device = self._mc_dict[alias]
            model = self._mc_models[alias]

            if speed == None:
                speed = model.default_speed

            await device.a_cmd_absolute(position=position, speed=speed)

    async def a_api_motor_stop(self, alias: str):
        if alias not in self._mc_dict.keys():
            logger.error(self._logger_context + f"Alias: {alias} does not exist!")
        else:
            device = self._mc_dict[alias]

            await device.a_cmd_stop()

    async def a_api_motor_close(self, alias: str, close: bool):
        if alias not in self._mc_dict.keys():
            logger.error(self._logger_context + f"Alias: {alias} does not exist!")
        else:
            model = self._mc_models[alias]

            if (model.open_position is not None) and (
                model.closed_position is not None
            ):
                if close:
                    await self.a_api_motor_absolute(
                        alias=alias, position=model.closed_position
                    )
                else:
                    await self.a_api_motor_absolute(
                        alias=alias, position=model.open_position
                    )
            else:
                logger.error(
                    self._logger_context
                    + f"Alias: {alias}, open and close position not defined in config!"
                )
