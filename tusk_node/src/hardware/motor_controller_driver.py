import struct
from enum import Enum
import asyncio
from loguru import logger

import os, sys

sys.path.insert(0, os.getcwd())

from local_lib.utils.serial_manager import SerialClientManager
from local_lib.utils.serial_client import SerialClient


class MotorControllerCRCError(Exception): ...


class MotorControllerState(Enum):
    _ = 0x00
    MOVING = 0x01
    IDLE = 0x02
    FAULT = 0x03


# Format Types
class _FT(Enum):
    BYTE_1_UNSIGNED = "B"
    BYTE_2_UNSIGNED = "H"


class MotorControllerDriver:
    _header = 0xAA

    # payload format
    _big_endian = ">"

    _f_str_cmd = (
        _big_endian
        + _FT.BYTE_1_UNSIGNED.value  # header
        + _FT.BYTE_1_UNSIGNED.value  # cmd_type
        + _FT.BYTE_2_UNSIGNED.value  # pulses
        + _FT.BYTE_1_UNSIGNED.value  # speed
        + _FT.BYTE_1_UNSIGNED.value  # direction
    )

    _num_bytes_res = 6
    _f_str_res = (
        _big_endian
        + _FT.BYTE_1_UNSIGNED.value  # header
        + _FT.BYTE_1_UNSIGNED.value  # response type
        + _FT.BYTE_2_UNSIGNED.value  # current position
        + _FT.BYTE_1_UNSIGNED.value  # state
    )

    # State Enum

    def __init__(self, alias: str, client: SerialClient) -> None:
        self._serial = client

        self._alias = alias

        self._logger_context = f"MotorControllerDriver {self._alias} | "

        self._curr_pos: int = 0
        self._state: MotorControllerState = MotorControllerState.IDLE

    def get_curr_pos(self) -> int:
        # logger.warning("get_curr_pos")
        return self._curr_pos

    def get_fault(self) -> bool:
        # logger.warning("get_fault")
        return self._state == MotorControllerState.FAULT

    def get_moving(self) -> bool:
        # logger.warning("get_moving")
        return self._state == MotorControllerState.MOVING

    async def a_init(self):
        logger.info(self._logger_context + "async init")
        await self._serial.open()
        # self._serial._reader.feed_eof()
        # await self._serial._reader.read()
        
        await asyncio.sleep(0.2)
        await self.a_cmd_home()
        logger.info(self._logger_context + "completed async init")

    async def a_close(self):
        logger.success(self._logger_context + "started async close")
        del self._serial

    def _crc(self, data: bytes) -> bytes:
        crc = 0
        for byte in data:
            crc ^= byte

        return bytes([crc])

    def _create_cmd_packet(
        self, command_type: int, pulses: int, speed: int, direction: int
    ):
        payload = struct.pack(
            self._f_str_cmd, *[self._header, command_type, pulses, speed, direction]
        )

        return payload + self._crc(data=payload)

    def _decode_res_packet(self, packet: bytes):
        res_crc = packet[-1]
        payload = packet[0:-1]
        calc_crc = self._crc(data=payload)
        if res_crc != calc_crc[0]:
            raise MotorControllerCRCError(
                f"{self._logger_context} CRC error, packet = {packet}"
            )
        else:
            data = struct.unpack(self._f_str_res, payload)
            logger.warning(data)
            response_type = data[1]
            self._curr_pos = data[2]
            self._state = MotorControllerState(data[3])

    async def _a_cmd(
        self, command_type: int, pulses: int = 0, speed: int = 0, direction: int = 0
    ):
        # construct packet
        packet = self._create_cmd_packet(
            command_type=command_type, pulses=pulses, speed=speed, direction=direction
        )

        res = await self._serial.write_read_bytes(
            data=packet, num=self._num_bytes_res, timeout=2
        )

        if res is not None:
            self._decode_res_packet(packet=res)

    async def _a_cmd_query(self):
        await self._a_cmd(command_type=0x03)

    async def _a_moving_wait(self):
        while self._state != (MotorControllerState.IDLE or MotorControllerState.FAULT):
            await self._a_cmd_query()
            logger.trace(self._logger_context + f"moving --> target = {self._curr_pos}")
            await asyncio.sleep(0)

    def _log(self):
        logger.trace(self._logger_context + f"moving --> target = {self._curr_pos}")

    async def a_cmd_home(self):
        logger.debug(self._logger_context + f"running HOME cmd!")
        await self._a_cmd(command_type=0x00)
        self._state = MotorControllerState.MOVING

        await self._a_moving_wait()

        logger.debug(self._logger_context + f"completed HOME cmd!")

    async def a_cmd_absolute(self, position: int, speed: int):
        logger.debug(
            self._logger_context
            + f"running ABSOLUTE cmd: pos = {position}, speed = {speed}!"
        )
        await self._a_cmd(command_type=0x02, pulses=position, speed=speed)
        self._state = MotorControllerState.MOVING

        await self._a_moving_wait()

        logger.debug(
            self._logger_context
            + f"completed ABSOLUTE cmd: pos = {position}, speed = {speed}!"
        )

    async def a_cmd_stop(self):
        logger.debug(self._logger_context + f"running STOP cmd!")
        await self._a_cmd(command_type=0x04)
        self._state = MotorControllerState.MOVING

        await self._a_moving_wait()

        logger.debug(self._logger_context + f"completed STOP cmd!")

    async def a_cmd_relative(self, position: int, speed: int, forward: bool):
        logger.debug(
            self._logger_context
            + f"running RELATIVE cmd: pos = {position}, speed = {speed}, forward = {forward}!"
        )
        direction = 0
        if forward:
            direction = 1
        else:
            direction = 2

        await self._a_cmd(command_type=0x01, pulses=position, direction=direction)

        await self._a_moving_wait()

        logger.debug(
            self._logger_context
            + f"completed RELATIVE cmd: pos = {position}, speed = {speed}, forward = {forward}!"
        )


if __name__ == "__main__":
    scm = SerialClientManager()

    async def a_main():

        client = await scm.a_add(
            serial_num="A4D131453C9CED11924BF76BE259FB3E", baudrate=115200
        )

        m = MotorControllerDriver(alias="MC1", client=client)

        # await m.a_cmd_relative(500, 125, False)
        # await asyncio.sleep(1)
        # await m.a_cmd_relative(500, 125, True)
        # await asyncio.sleep(1)
        # await m.a_cmd_relative(500, 125, False)
        # await asyncio.sleep(1)
        # await m.a_cmd_relative(500, 125, True)
        # await asyncio.sleep(1)
        # await m.a_cmd_relative(100, 125, False)
        # await asyncio.sleep(1)
        await m._serial.open()
        await m.a_cmd_home()
        await asyncio.sleep(2)

        while True:

            await m.a_cmd_absolute(position=12500, speed=200)
            await asyncio.sleep(2)
            await m.a_cmd_absolute(position=2000, speed=200)
            m._log()

    asyncio.run(a_main())
