from loguru import logger
from typing import Dict, List, Union, Optional, Tuple
import asyncio

import sys, os

sys.path.insert(0, os.getcwd())

# logger.remove()
# logger.add(sys.stderr, level = "TRACE")


from local_lib.utils.serial_client import SerialClient
from local_lib.utils.abstractDrivers import PortRouter


class UnreferencedSerialPortError(Exception): ...


class MismatchedBaudrateError(Exception): ...


class SerialNotFoundError(Exception): ...


class SerialDevice:

    def __init__(
        self,
        serial_num: str,
        baudrate: int,
        timeout: float,
        eol=None,
        pid: Optional[str] = None,
        vid: Optional[str] = None,
        port: Optional[str] = None,
    ):

        self._serial_num = serial_num
        self._pid = pid
        self._vid = vid
        self._baudrate = baudrate
        self._timeout = timeout
        self._eol = eol

        self._count = 0
        if port is not None:
            self._port = port
        else:
            self._port = PortRouter(serial_number=serial_num, vid=vid, pid=pid).port

        if self._port is not None:
            self._client = SerialClient(
                url=self._port,
                baudrate=self._baudrate,
                timeout=self._timeout,
                eol=self._eol,
            )
        else:
            raise SerialNotFoundError(
                f"No port found for serial_number={self._serial_num}, pid={self._pid}, and vid={self._vid}"
            )

    def __repr__(self) -> str:

        device = f"\tserial_num: {self._serial_num}\n\tcount: {self._count}\n\tport: {self._port}\n\tbaudrate: {self._baudrate}\n\ttimeout: {self._timeout}"

        return device

    def _get_key(self) -> str:
        l = [self._serial_num, self._pid, self._vid]
        s = ""
        for name in l:
            if name is not None:
                s = s + name + "_"
        if s[-1] == "_":
            s = s[:-1]

        if len(s) == 0 and self._port is not None:
            return self._port
        else:
            return s

    async def a_get_client(self):
        if not self._client._open:
            await self._client.open()
        return self._client

    async def a_check_baudrate(self, baudrate: int):
        if baudrate == self._baudrate:
            logger.debug(
                f"SerialDevice: port with serial_num = {self._get_key()} matches desired baudrate = {baudrate}."
            )
        else:
            raise MismatchedBaudrateError(
                f"SerialDevice: port with device = {self._get_key()} does not match desired baudrate = {baudrate}."
            )

    async def a_get_count(self):
        return self._count

    async def a_inc(self) -> int:
        self._count = self._count + 1
        return self._count

    def a_dec(self) -> int:
        if self._count > 0:
            self._count = self._count - 1
            return self._count
        else:
            raise UnreferencedSerialPortError(
                f"Serial port occupying device = {self._get_key()} is not referenced by any devices. Cannot decrement reference count."
            )


class SerialClientManager:

    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(SerialClientManager, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:

        if not hasattr(self, "initialized"):
            self._devices: Dict[str, SerialDevice] = {}

            logger.info(f"SerialClientManager: Completed sync init.")

            self.initialized = True

    def __repr__(self) -> str:
        devices = "SerialClientManager Serial Device List:\n"

        for key in self._devices.keys():
            devices = devices + f"Key = {key}\n"
            devices = devices + self._devices[key].__repr__()
            devices = devices + "\n"

        return devices

    def _get_key(
        self,
        serial_num: str,
        pid: Optional[str] = None,
        vid: Optional[str] = None,
        port: Optional[str] = None,
    ) -> str:
        if (pid is not None) and (vid is not None):
            return f"{serial_num}_{pid}_{vid}"
        elif pid is not None:
            return f"{serial_num}_{pid}"
        elif vid is not None:
            return f"{serial_num}_{vid}"
        elif port is not None:
            return port
        else:
            return serial_num

    def _search_by_serial_num(self, serial_num: str) -> str:
        res_key = ""
        for key in self._devices.keys():
            if serial_num == key.split("_")[0]:
                res_key = key

        return res_key

    def _search_and_get_key(
        self,
        serial_num: str,
        pid: Optional[str] = None,
        vid: Optional[str] = None,
        port: Optional[str] = None,
    ) -> Tuple[bool, str]:
        key = self._search_by_serial_num(serial_num=serial_num)
        if len(key) > 0:
            return (True, key)
        else:
            key = self._get_key(serial_num=serial_num, pid=pid, vid=vid, port=port)
            return (False, key)

    async def a_add(
        self,
        serial_num: str,
        baudrate: int,
        timeout: float = 2,
        eol=None,
        pid: Optional[str] = None,
        vid: Optional[str] = None,
        port: Optional[str] = None,
    ) -> SerialClient:

        # Search for key and create if it does not exit:
        key_exists, key = self._search_and_get_key(
            serial_num=serial_num, pid=pid, vid=vid, port=port
        )

        # if key does not exist, create new one using pid, vid, and serial_num
        if not key_exists:
            logger.trace(f"Device = {key} not found in devices dict.")
            try:
                self._devices[key] = SerialDevice(
                    serial_num=serial_num,
                    pid=pid,
                    vid=vid,
                    baudrate=baudrate,
                    timeout=timeout,
                    eol=eol,
                    port=port,
                )
            except SerialNotFoundError as e:
                raise e

            logger.info(f"Initialized new SerialDevice for device = {key}.")
        else:
            logger.info(f"Found device = {key} already initialized.")

        # Check if another key has the same serial num to select which key to use
        device = self._devices[key]
        try:
            await device.a_check_baudrate(baudrate=baudrate)

            client = await self._devices[key].a_get_client()
            count = await self._devices[key].a_inc()

            logger.info(
                f"Incremented references (count = {count}) to SerialDevice with device = {key}."
            )

            return client

        except MismatchedBaudrateError as err:
            raise err

        except SerialNotFoundError as err:
            raise err

    async def a_remove(
        self,
        serial_num: str,
        pid: Optional[str] = None,
        vid: Optional[str] = None,
        port: Optional[str] = None,
    ):
        key_exists, key = self._search_and_get_key(
            serial_num=serial_num, pid=pid, vid=vid, port=port
        )
        if key_exists:
            device = self._devices.pop(key)
            await device._client.close()
            del device
        else:
            logger.warning(f"Serial device = {key} does not exist, cannot remove.")

    async def a_dec(
        self,
        serial_num: str,
        pid: Optional[str] = None,
        vid: Optional[str] = None,
        port: Optional[str] = None,
    ):
        key_exists, key = self._search_and_get_key(
            serial_num=serial_num, pid=pid, vid=vid, port=port
        )
        if key_exists:

            try:
                count = self._devices[key].a_dec()
                logger.info(
                    f"Decremented references (count = {count}) to SerialDevice with device = {key}."
                )

                if count == 0:
                    await self.a_remove(
                        serial_num=serial_num, pid=pid, vid=vid, port=port
                    )
                    logger.info(
                        f"Deleted SerialDevice with device = {key} due to no active references."
                    )

            except UnreferencedSerialPortError as err:
                logger.exception(err)
        else:
            logger.warning(f"Serial device = {key} does not exist, cannot decrement.")


if __name__ == "__main__":

    async def a_main():
        SCM = SerialClientManager()
        client = await SCM.a_add(
            serial_num="0001", timeout=3, baudrate=9600, pid="ea60", vid="10c4"
        )
        logger.success(SCM)
        client = await SCM.a_add(
            serial_num="0001", timeout=3, baudrate=9600, pid="ea60"
        )
        logger.success(SCM)
        client = await SCM.a_add(serial_num="0001", timeout=3, baudrate=9600)
        logger.success(SCM)

        await SCM.a_dec(serial_num="0001")
        await SCM.a_dec(serial_num="0001", pid="ea60")
        await SCM.a_dec(serial_num="0001", pid="ea60")

    asyncio.run(a_main())
