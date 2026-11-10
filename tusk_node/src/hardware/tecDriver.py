import os, sys

sys.path.insert(0, os.getcwd())
import logging
from typing import Union, Optional
from serial import SerialException
import time

# from pynput import keyboard
import os
import asyncio
from loguru import logger
from tusk_node.src.utils.abstractDrivers import HardwareService
from tusk_node.src.utils.abstractDrivers import PortRouter
from mecom import MeCom, ResponseException, WrongChecksum
from local_lib.utils.task_tracking import TaskManager


# default queries from command table below
DEFAULT_QUERIES = [
    "loop status",
    "object temperature",
    # "target object temperature",
    "ramp temperature",
    "output current",
    "output voltage",
    "proximity width",
    "coarse temp ramp",
]

# syntax
# { display_name: [parameter_id, unit], }
COMMAND_TABLE = {
    "loop status": [1200, ""],
    "object temperature": [1000, "degC"],
    # "target object temperature": [1010, "degC"],
    "output current": [1020, "A"],
    "output voltage": [1021, "V"],
    "sink temperature": [1001, "degC"],
    "ramp temperature": [1011, "degC"],
    "proximity width": [3002, "degC"],
    "coarse temp ramp": [3003, "degC/s"],
}


class MeerstetterTEC(object):
    """
    Controlling TEC devices via serial.
    """

    def _tearDown(self):
        self.session().stop()

    def __init__(
        self,
        serialnum: str,
        alias: str,
        channel=1,
        ramp_rate: Union[int, float] = 5,
        max_temp: Union[int, float] = 105,
        sampling_period: Union[int, float] = 0.2,
        queries=DEFAULT_QUERIES,
        *args,
        **kwars,
    ):

        assert channel in (1, 2)
        self.channel = channel
        self.port = PortRouter(serial_number=serialnum).port
        self.queries = queries
        self._session = None
        self.file_name = None
        self.file_path = None
        self.coarse_temp_ramp = ramp_rate
        self._enabled = False
        self.serialnum = serialnum
        self.alias = alias
        self.fan_state = {1: False, 2: False}

        self.loop_status = None
        self.object_temperature = None
        self.target_object_temperature = None
        self.current = None
        self.voltage = None

        self.maxTemp = max_temp

        self.getDataInterval = sampling_period

        self.pcrComplete = False

        # logger.debug("Right before self._connect")
        self._connect()
        # logger.debug("Right after self._connect")
        self.startTime = time.perf_counter()
        self.elapstedTime = time.perf_counter() - self.startTime

        self.taskManager = TaskManager(name=f"tecDriver_{alias}")

    async def async_init(self):
        logger.debug(f"Running async init for TEC alias={self.alias}")

        await self.taskManager.a_init()

        await self.taskManager.schedule_task(
            key="data_collection", coro=self.getData_coroutine()
        )

    async def async_stop(self):
        await self.taskManager.cancel_all_tasks()

    def _connect(self):
        # open session
        try:
            self._session = MeCom(serialport=self.port)
            # logger.debug(f"This is the MeCom object: {self._session}")
            # get device address
            self.address = self._session.identify()
            logger.info(f"TEC connected to device address: {self.address}")

            # Initialize fan control on connect
            #self.init_fan_control()

        except Exception as err:
            logger.error(f"Cannot connect to TEC alias = {self.alias}")
            logger.exception(err)
            if isinstance(self._session, MeCom):
                self._session.ser._checkClosed()
                logger.debug(f"TEC COM port closed status: {self._session.ser.closed}")

    def session(self):
        if self._session is None:
            self._connect()
        return self._session
    
    # FAN CONTROL

    def configure_fan_gpio(self):
        """
        Configure GPIO3 -> Fan Channel 1
        Configure GPIO4 -> Fan Channel 2
        """

        logger.info("Configuring GPIO3 -> Channel 1, GPIO4 -> Channel 2")

        self._configure_single_gpio(instance=3, channel=1)
        self._configure_single_gpio(instance=4, channel=2)


    def _configure_single_gpio(self, instance: int, channel: int):

        # 6100 - GPIO Function → Fan PWM (5)
        self.session().set_parameter(
            parameter_id=6100,
            value=5,
            address=self.address,
            parameter_instance=instance,
        )

        # 6101 - GPIO Level Assignment → Positive (0)
        self.session().set_parameter(
            parameter_id=6101,
            value=0,
            address=self.address,
            parameter_instance=instance,
        )

        # 6102 - GPIO Hardware Configuration → OUT PushPull (3)
        self.session().set_parameter(
            parameter_id=6102,
            value=3,
            address=self.address,
            parameter_instance=instance,
        )

        # 6103 - GPIO Channel Assignment
        self.session().set_parameter(
            parameter_id=6103,
            value=channel,
            address=self.address,
            parameter_instance=instance,
        )


    def configure_fan_parameters(self):
        """
        Configure fan controller parameters for BOTH channels
        """

        logger.info("Configuring fan parameters for channels 1 and 2")

        for channel in [1, 2]:

            # 6230 - PWM Frequency
            # self.session().set_parameter(
            #     parameter_id=6230,
            #     value=1,
            #     address=self.address,
            #     parameter_instance=channel,
            # )

            # # 6212 - KP
            # self.session().set_parameter(
            #     parameter_id=6212,
            #     value=1.0,
            #     address=self.address,
            #     parameter_instance=channel,
            # )

            # 6220 - Minimum Speed
            self.session().set_parameter(
                parameter_id=6220,
                value=7000,
                address=self.address,
                parameter_instance=channel,
            )

            # 6226 - Fan Surveillance
            self.session().set_parameter(
                parameter_id=6226,
                value=0,
                address=self.address,
                parameter_instance=channel,
            )


    def set_fan_enable(self, enable: bool, channel: int):
        """
        Enable or disable fan controller per channel
        """

        if channel not in (1, 2):
            raise ValueError("Fan channel must be 1 or 2")

        value = 1 if enable else 0

        self.session().set_parameter(
            parameter_id=6200,
            value=value,
            address=self.address,
            parameter_instance=channel,
        )

        self.fan_state[channel] = enable

        logger.info(
            f"Fan control {'ENABLED' if enable else 'DISABLED'} for channel {channel}"
        )


    def init_fan_control(self):
        """
        Initialize fan configuration for both channels
        """
        self.configure_fan_gpio()
        #self.configure_fan_parameters()

        # Start with both disabled
        self.set_fan_enable(False, channel=1)
        self.set_fan_enable(False, channel=2)


    def get_data(self):
        data = {}
        for description in self.queries:
            id, unit = COMMAND_TABLE[description]
            try:
                value = self.session().get_parameter(
                    parameter_id=id,
                    address=self.address,
                    parameter_instance=self.channel,

                )
                # print(id)
                # print(self.address)
                # print(self.channel  )
                data.update({description: (value, unit)})
            except (ResponseException, WrongChecksum) as ex:
                self.session().stop()
                self._session = None
                logger.critical(
                    f"TEC with alias={self.alias} has been disconnected - reinitialization required!"
                )

                self.loop_status = None
                self.object_temperature = None
                # self.target_object_temperature = None
                self.current = None
                self.voltage = None
                self.elapsedTime = None

                return

        # Only occurs when all data is collected:
        self.loop_status = data["loop status"][0]
        self.object_temperature = data["object temperature"][0]
        # self.target_object_temperature = data["target object temperature"][0]
        self.current = data["output current"][0]
        self.voltage = data["output voltage"][0]
        self.elapsedTime = time.perf_counter() - self.startTime

    def set_temp(self, _value):
        """
        Set object temperature of channel to desired value.
        :param value: float
        :param channel: int
        :return:
        """
        # assertion to explicitly enter floats
        value = float(_value)
        logger.info(f"set object temperature for channel {self.channel} to {value} C")
        # store locally
        self.target_object_temperature = value
        #self.loop_status = 1
        return self.session().set_parameter(
            parameter_id=3000,
            value=value,
            address=self.address,
            parameter_instance=self.channel,
        )

    def set_proximityWidth(self, _value):
        """
        Set proximity width of channel to desired value.
        :param value: float
        :param channel: int
        :return:
        """
        # assertion to explicitly enter floats
        value = float(_value)
        logger.info(f"set proximity width for channel {self.channel} to {value} C")
        return self.session().set_parameter(
            parameter_id=3002,
            value=value,
            address=self.address,
            parameter_instance=self.channel,
        )

    def set_coarseTempRamp(self, _value):
        """
        Set coarse ramp temperature of channel to desired value.
        :param value: float
        :param channel: int
        :return:
        """
        # assertion to explicitly enter floats
        value = float(_value)
        self.coarse_temp_ramp = value
        logger.info(
            f"set coarse ramp temperature for channel {self.channel} to {value} C/s"
        )
        return self.session().set_parameter(
            parameter_id=3003,
            value=value,
            address=self.address,
            parameter_instance=self.channel,
        )

    def _set_enable(self, enable=True):
        """
        Enable or disable control loop
        :param enable: bool
        :param channel: int
        :return:
        """
        value, description = (1, "enabling") if enable else (0, "disabling")
        logger.info(f"{description} loop for channel {self.channel}")
        return self.session().set_parameter(
            value=value,
            parameter_name="Status",
            address=self.address,
            parameter_instance=self.channel,
        )
    
    # def _set_enable(self, enable=True):
    #     """
    #     Enable or disable control loop
    #     :param enable: bool
    #     :param channel: int
    #     :return:
    #     """
    #     value, description = (1, "enabling") if enable else (0, "disabling")
    #     logger.info(f"{description} loop for channel {self.channel}")
    #     return self.session().set_parameter(
    #         parameter_id=1200,
    #         value=value,
    #         address=self.address,
    #         parameter_instance=self.channel,
    #     )
    
    # def _set_enable(self, enable=True):

    #     value = 1 if enable else 0
    #     logger.info(f"{'enabling' if enable else 'disabling'} loop for channel {self.channel}")

    #     return self.session().set_parameter(
    #         parameter_id=2010,
    #         value=value,
    #         address=self.address,
    #         parameter_instance=self.channel,
    # )

    async def enable(self):
        """
        Turns power stage on for Ch1
        """
        self._enabled = True
        self.createFile()
        await self.taskManager.schedule_task(
            key="emergency_stop", coro=self.emergencyStop_coroutine()
        )
        return self._set_enable(True)

    async def disable(self):
        """
        Turns power stage off for Ch1
        """

        self._enabled = False
        return self._set_enable(False)

    def check_loop_stability(self) -> bool:
        temp1 = self.loop_status == 2
        temp2 = abs(self.target_object_temperature - self.object_temperature) < 0.25
        # print(f"Checking loop stability: {(temp1 and temp2)}")
        return temp1 and temp2

    # def check_loop_stability(self) -> bool:
    #     # if (
    #     #     self.loop_status is None
    #     #     or self.object_temperature is None
    #     #     or self.target_object_temperature is None
    #     # ):
    #     #     return False

    #     if None in (
    #         self.loop_status,
    #         self.object_temperature,
    #         self.target_object_temperature,
    #     ):
    #         return False

    #     return (
    #         self.loop_status == 2
    #         and abs(self.target_object_temperature - self.object_temperature) < 0.25
    #     )
    
    # # def check_loop_stability(self) -> bool:
    # #     return self.loop_status == 2

    async def sync_setTemp(self, temp: float) -> bool:
        try:
            print(f"printing _enabled {self._enabled}")
            assert self._enabled == True
            resp = self.set_temp(temp)
            await asyncio.sleep(0.1)
            self.get_data()
            print(f"this is the set_temp() resp: {resp}")
            await asyncio.sleep(0.1)
        except Exception as err:
            logger.exception(err)

        # while True:
    
        #     # DEBUG PRINT HERE
        #     print(
        #         "loop_status:",
        #         self.loop_status,
        #         "object_temp:",
        #         self.object_temperature,
        #         "target:",
        #         self.target_object_temperature,
        #     )
        #     if self.check_loop_stability():
        #         break
        #     await asyncio.sleep(0.1)
        
        while True:

            power = None
            if self.current is not None and self.voltage is not None:
                power = self.current * self.voltage

            print(
                f"[TEC {self.alias}] "
                f"Status: {self.loop_status} | "
                f"Temp: {self.object_temperature:.2f}°C | "
                f"Target: {self.target_object_temperature:.2f}°C | "
                f"I: {self.current:.3f} A | "
                f"V: {self.voltage:.3f} V | "
                f"P: {power:.3f} W" if power is not None else "P: None"
            )

            if self.check_loop_stability():
                break

            await asyncio.sleep(0.1)

    async def getData_coroutine(self, _interval: Optional[float] = None):
        if _interval is not None:
            self.getDataInterval = _interval

        while True:
            self.get_data()
            temp_data = f"{time.time()} {self.loop_status} {self.object_temperature} {self.target_object_temperature} {self.current} {self.voltage}\n"
            # print(temp_data)
            if self._enabled is True:
                await asyncio.sleep(self.getDataInterval)
                if self.file_path is not None:
                    self.appendFile(temp_data)
            else:
                await asyncio.sleep(5)

    async def emergencyStop_coroutine(self):
        while True:
            await asyncio.sleep(0.001)
            if self.object_temperature >= self.maxTemp:
                self.disable()
                raise Exception(
                    f"Max temperature has been exceeded, shutting off TEC (ID: {self.alias})."
                )

    async def set_temp_hold(self, temp: float, hold: Union[float, int], overshoot_temp: Optional[float], overshoot_delay: Optional[Union[float,int]]):
        if (overshoot_temp is not None):
            if overshoot_temp > 0:
                logger.info(f"Setting overshoot_temp at {overshoot_temp}C, delaying {overshoot_delay} secs")
                await self.sync_setTemp(overshoot_temp)
                if overshoot_delay is not None:
                    await asyncio.sleep(overshoot_delay)
        await self.sync_setTemp(temp)
        logger.info(f"Reached stability at {temp}C, waiting {hold} secs")
        await asyncio.sleep(hold)
        logger.info(f"{hold} secs have elapsed")

    def create_getData_loop(self):
        self.getData_loop = asyncio.get_running_loop
        # asyncio.set_event_loop(self.getData_loop)

    def createFile(self):
        """
        Creates files in ./test_data with filename = date_time_temp.txt
        """
        named_tuple = time.localtime()  # get struct_time
        time_string = time.strftime("%m%d%Y_%H%M%S", named_tuple)

        self.file_name = time_string + "_temp.txt"
        self.file_path = os.path.join(f"./data/tec/{self.serialnum}", self.file_name)
        if not os.path.exists(f"./data/tec/{self.serialnum}"):
            os.makedirs(f"./data/tec/{self.serialnum}")

        try:
            f = open(self.file_path, "x")
            f.close()

        except Exception as e:
            logging.error(e)

    def appendFile(self, val: Union[int, float]):
        """
        Appends val to fil created by self.createFile() method
        """
        f = open(self.file_path, "a")
        f.write(val)
        f.close()


async def async_main(_mc: MeerstetterTEC):
    # _mc.create_getData_loop()
    # _mc.init_getData_loop()

    try:
        await asyncio.gather(
            _mc.getData_coroutine(0.01),
            _mc.heatingCurve_coroutine_2(),
            _mc.emergencyStop_coroutine(),
        )
    except Exception as e:
        print(e)


if __name__ == "__main__":
    # start logging
    logging.basicConfig(
        level=logging.DEBUG, format="%(asctime)s:%(module)s:%(levelname)s:%(message)s"
    )

    # initialize controller
    async def amain():
        mc = MeerstetterTEC(serialnum="DK0FPV2K")
        await mc.async_init()
        mc.disable()

        mc.createFile()

        while True:
            await mc.taskManager.list_tasks()
            await asyncio.sleep(1)

    loop = asyncio.get_event_loop()
    asyncio.ensure_future(amain())
    loop.run_forever()

    # asyncio.run(async_main(mc))

    # mc.set_temp(45.0)
    # mc.set_coarseTempRamp(6.784549236297607) #6.784549236297607
    # mc.set_proximityWidth(23.007049560546875) #23.007049560546875
    # mc.enable()

    # flag = False
    # while(True):
    #     mc.get_data()
    #     temp_data = f'{mc.loop_status} {mc.object_temperature} {mc.target_object_temperature} {mc.current} {mc.voltage}\n'
    #     print(temp_data)
    #     mc.appendFile(temp_data)

    #     if (mc.loop_status == 2 and not flag):
    #         mc.set_temp(28.0)
    #         flag = True


### Removed from Meerstetter class:
# async def heatingCurve_coroutine_1(self):
# await self.enable()
# await self.set_temp_hold(95.0,5)

# for i in range(2):
#     await self.set_temp_hold(95.0,10)
#     await self.set_temp_hold(65.0,10)
#     await self.set_temp_hold(72.0,10)

# self.disable()
# self.pcrComplete = True

# async def heatingCurve_coroutine_2(self):
# self.set_coarseTempRamp(3.0)
# await self.enable()
# await self.set_temp_hold(94.0,300)

# for i in range(10):
#     print(f'\n\n\n Cycle 1.{i}\n\n\n')
#     await self.set_temp_hold(94.0,30)
#     await self.set_temp_hold(49.5,30)
#     await self.set_temp_hold(65.0,45)

# for i in range(30):
#     print(f'\n\n\n Cycle 2.{i}\n\n\n')
#     await self.set_temp_hold(94.0,30)
#     await self.set_temp_hold(62.0,30)
#     await self.set_temp_hold(65.0,45)

# await self.set_temp_hold(65.0,120)

# self.disable()
# self.pcrComplete = True


# async def heatingCurve_coroutine_3_mini(self):
# self.set_coarseTempRamp(3.0)
# await self.enable()
# await self.set_temp_hold(94.0,15)

# self.disable()
# self.pcrComplete = True
