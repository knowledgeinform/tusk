### For Testing
import os, sys

sys.path.insert(0, os.getcwd())

from loguru import logger
from tusk_node.src.hardware.tecDriver import MeerstetterTEC
from models.device_models.device_models_top import Py_Device
from models.api_models.tec_api_models import Py_TEC_Status
from typing import Dict, Union, Optional
import asyncio


class RegisterTEC_Error(Exception):
    pass


class ProximityWidthError(Exception):
    pass


class RampRateError(Exception):
    pass


class HoldTargetTempError(Exception):
    pass


class HoldTimeError(Exception):
    pass


class tecManager:
    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(tecManager, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:
        if not hasattr(self, "initialized"):
            self.TEClist: Dict[str, MeerstetterTEC] = {}
            self.TEC_serialList = {}
            self.status: Dict[str, Py_TEC_Status] = {}

            # Preset values
            self.max_ramp_rate = 5  # deg C
            self.max_temp = {}

        self.initialized = True

    async def _registerTEC(self, alias: str, serialnum: str):
        tec = None
        try:
            tec = MeerstetterTEC(serialnum=serialnum, alias=alias)
        except Exception as err:
            logger.exception(err)
            logger.error(f"This is the type of tec: {tec}")
            del tec

        try:
            if isinstance(tec, MeerstetterTEC):
                self.TEClist[alias] = tec
                logger.debug(
                    f"MeerstetterTEC Object added to TEClist with alias={alias}"
                )
                await self.TEClist[alias].async_init()
                self.TEC_serialList[alias] = serialnum
                if self.TEClist[alias].loop_status is not None:
                    raise RegisterTEC_Error(
                        f"Something went wrong trying to register TEC {alias} - {serialnum} into system."
                    )
        except Exception as err:
            logger.error(
                f"Failed to register TEC with alias = {alias} and serialnum = {serialnum}"
            )
            logger.exception(err)

    async def register_devices(self, config_file: Py_Device):

        if len(self.TEClist.keys()) == 0:
            logger.debug("Registering TEC devices.")
            tecDeviceDict = config_file.tec
            for alias in tecDeviceDict.keys():
                tecConfigDict = tecDeviceDict[alias]
                await self._registerTEC(
                    alias=alias, serialnum=tecConfigDict.usb_interface.serial_number
                )
            logger.debug("Completed TEC device registration.")
        else:
            logger.debug(
                "TEC devices have already been registered. Clearing all TEC devices."
            )
            await self.clear_devices()
            await asyncio.sleep(0.1)
            await self.register_devices(config_file=config_file)

    async def clear_devices(self):
        for alias in self.TEClist.keys():
            try:
                self.TEClist[alias]._tearDown()
                await self.TEClist[alias].async_stop()

            except Exception as err:
                logger.error(f"Failed to close COM port for TEC: {alias}")
                logger.exception(err)

        self.TEClist.clear()

        delattr(self, "initialized")
        self.__init__()

    def removeTEC(self, alias):
        self.TEClist.pop(alias)

    def statusTEC(self) -> Optional[Dict[str, Py_TEC_Status]]:
        try:
            if len(self.TEClist.keys()) > 0:
                for alias in self.TEClist.keys():
                    self.TEClist[alias].get_data()

                    self.status[alias] = Py_TEC_Status(
                        com_port=self.TEClist[alias].port,
                        serial_num=self.TEC_serialList[alias],
                        enabled=self.TEClist[alias]._enabled,
                        current_temp=self.TEClist[alias].object_temperature,
                        loop_status=self.TEClist[alias].loop_status,
                        # target_temp=self.TEClist[alias].target_object_temperature,
                        temp_ramp_rate=self.TEClist[alias].coarse_temp_ramp,
                        fan_channel_1_enabled=self.TEClist[alias].fan_state.get(1),
                        fan_channel_2_enabled=self.TEClist[alias].fan_state.get(2),
                    )

                return self.status
            else:
                return None
        except Exception as err:
            logger.exception(err)

    async def setTempProfile(self, alias: str, ramp_rate: Union[int, float]):
        if ramp_rate is not None:
            if ramp_rate > 0 and ramp_rate <= self.max_ramp_rate:
                self.TEClist[alias].set_coarseTempRamp(ramp_rate)
            elif ramp_rate < 0:
                raise RampRateError(
                    "Error: Negative value entered for Temperature Ramp Rate."
                )
            elif ramp_rate > self.max_ramp_rate:
                raise RampRateError(
                    f"Error: Value entered for Temperature Ramp Rate is outside the acceptable range. Please enter a value between 0.1 and {self.max_ramp_rate} deg C."
                )
        else:
            raise RampRateError("Error: Ramp rate value is set to NONE")

    async def setTempHold(
        self, alias: str, target_temp: Union[int, float], hold_time: Union[int, float], overshoot_temp: Optional[float] = None, overshoot_delay: Optional[Union[float,int]] = None
    ):
        self.max_temp[alias] = self.TEClist[alias].maxTemp

        try:
            if target_temp < 0:
                raise HoldTargetTempError(
                    "Error: Negative value entered for Set Temp Hold."
                )
            elif target_temp >= self.max_temp[alias]:
                raise HoldTargetTempError(
                    f"Error: Temperature value for Set Temp Hold cannot exceed {self.max_temp[alias]} deg C."
                )

            if hold_time < 0:
                raise HoldTimeError(
                    "Error: Negative time was entered for Set Temp Hold."
                )

            # if self.TEClist[alias]._enabled ==True and isinstance(self.TEClist[alias], bool):
            if self.TEClist[alias]._enabled is True:
                logger.trace("TEC is enabled, running set_temp_hold")
                await self.TEClist[alias].set_temp_hold(
                    temp=target_temp, hold=hold_time, overshoot_temp=overshoot_temp,overshoot_delay=overshoot_delay
                )
            else:
                await self.TEClist[alias].enable()
                logger.trace("TEC is enabled, running set_temp_hold")
                await self.TEClist[alias].set_temp_hold(
                    temp=target_temp, hold=hold_time, overshoot_temp=overshoot_temp,overshoot_delay=overshoot_delay
                )

        except Exception as err:
            logger.exception(err)

    async def enableTEC(self, alias: str):
        await self.TEClist[alias].enable()

    async def disableTEC(self, alias: str):
        await self.TEClist[alias].disable()

    # FAN CONTROL

    # async def setFanEnable(self, alias: str, enable: bool):
    #     if alias in self.TEClist:
    #         self.TEClist[alias].set_fan_enable(enable)
    #     else:
    #         raise Exception(f"TEC alias {alias} not registered")


    async def setFanEnable(self, alias: str, channel: int, enable: bool):
        """
        Enable or disable fan controller per channel.
        channel must be 1 or 2.
        """

        if alias not in self.TEClist:
            raise Exception(f"TEC alias {alias} not registered")

        if channel not in (1, 2):
            raise ValueError("Fan channel must be 1 or 2")

        try:
            self.TEClist[alias].set_fan_enable(enable=enable, channel=channel)
        except Exception as err:
            logger.exception(
                f"Failed to set fan enable for alias={alias}, channel={channel}"
           )
            raise

    async def enableFan(self, alias: str, channel: int):
        await self.setFanEnable(alias=alias, channel=channel, enable=True)

    async def disableFan(self, alias: str, channel: int):
        await self.setFanEnable(alias=alias, channel=channel, enable=False)

# for testing
# TEC serial: DK0FPV2KA
if __name__ == "__main__":
    import time

    async def data_task(classInst: tecManager):
        start_time = time.time()
        while (time.time() - start_time) < 15:
            data = classInst.statusTEC()
            logger.info(data)
            await asyncio.sleep(0)

    async def async_main():

        classInst = tecManager()
        tecAlias = "TEC-1"
        tecSerial = "DK0FPV2K"
        await classInst.registerTEC(alias=tecAlias, serialnum=tecSerial)
        status = classInst.statusTEC()
        logger.debug(status)

        await classInst.setTempProfile(alias=tecAlias, ramp_rate=1)
        data_coro = data_task(classInst=classInst)
        temp_coro = classInst.setTempHold(
            alias=tecAlias, target_temp=90.0, hold_time=10
        )
        await asyncio.gather(data_coro, temp_coro)

        await classInst.disableTEC(alias=tecAlias)
        data = classInst.statusTEC()
        logger.info(data)

    # loop = asyncio.get_event_loop()
    asyncio.run(async_main())
    # loop.run_forever()
