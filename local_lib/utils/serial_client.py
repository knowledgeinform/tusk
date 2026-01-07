import asyncio
from loguru import logger
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Union, List
import serial_asyncio


class EOLMissingError(Exception): ...


class SerialPortClosedError(Exception): ...


class SerialClient:
    "Serial client."

    def __init__(self, url: str, baudrate: int, timeout: float, eol=None):
        self._url = url
        self._baudrate = baudrate
        self._eol: Optional[bytes] = eol
        self._open = False
        self._timeout = timeout
        self._timeouts = 0
        self._max_timeouts = 10

        self._request_count = 0
        self._request_count_lock = asyncio.Lock()

        self._reader: asyncio.StreamReader
        self._writer: asyncio.StreamWriter
        self._write_read_lock = asyncio.Lock()

    def isOpen(self) -> bool:
        return self._open

    async def open(self):
        """Instantiate StreamReader and StreamWriter objects."""
        if not self._open:
            self._reader, self._writer = await serial_asyncio.open_serial_connection(
                url=self._url, baudrate=self._baudrate
            )
            logger.info(
                f"Async StreamReader and StreamWriter instantiated for address: {self._url} at {self._baudrate} baud"
            )
            self._open = True

    async def close(self):
        """Closes the StreamWriter instance. The StreamReader instance does not need to be closed."""

        self._writer.close()
        await self._writer.wait_closed()
        self._open = False

    async def _read_bytes(self, num: int) -> bytes:
        """Function to read an exact number of bytes from the device.

        Args:
            num (int): Number of bytes to be read from StreamReader including terminating chars.

        Raises:
            IncompleteReadError: when exact number of bytes have not been read from the stream.
        """

        if not self._open:
            await self.open()

        return await self._reader.readexactly(n=num)

    def _select_eol(self, eol: Optional[bytes]) -> bytes:
        local_eol: bytes

        if isinstance(eol, bytes):
            local_eol = eol
        elif isinstance(self._eol, bytes):
            local_eol = self._eol
        else:
            raise EOLMissingError(f"No EOL character was provided to the read_lines function for address: {self._url}")

        return local_eol

    async def _read_lines(self, num: int = 1, eol: Optional[bytes] = None) -> List[bytes]:
        """Function to read a given number of lines from the device. This function requires an eol to be provided upon
        instantiation of the object or through the function.

        Args:
            num (int, optional): Number of lines to read from device. Defaults to 1.

        Returns:
            List[bytes]: List of lines of type bytes.

        Raises:
            EOLMissingError: No EOL character was provided upon class instantiation or passed as function arg.
        """

        if not self._open:
            await self.open()

        local_eol = self._select_eol(eol=eol)

        lines: List[bytes] = []

        for _ in range(num):
            line = await self._reader.readuntil(separator=local_eol)
            lines.append(line)

        return lines

    async def _write(self, data: bytes):
        """Function to write a bytes object to the device.

        Args:
            data (bytes): data to be sent to device in bytes.
        """
        if not self._open:
            await self.open()

        self._writer.write(data=data)
        await self._writer.drain()

    async def _write_line(self, data: bytes, eol: Optional[bytes] = None):

        local_eol = self._select_eol(eol=eol)

        line = data + local_eol

        await self._write(data=line)

    async def _update_request_count(self, increment: bool):
        if increment:
            async with self._request_count_lock:
                self._request_count = self._request_count + 1
        else:
            async with self._request_count_lock:
                self._request_count = self._request_count - 1

    async def write_read_bytes(self, data: bytes, num: int = 0, timeout: int = 5) -> Optional[bytes]:

        # Increment the request count prior to writing to serial bus.
        await self._update_request_count(increment=True)

        async with asyncio.timeout(timeout):
            resp: Optional[bytes] = None
            async with self._write_read_lock:
                await self._write(data=data)

                if num > 0:
                    resp = await self._read_bytes(num=num)

        await self._update_request_count(increment=False)

        return resp

    async def write_read_lines(self, data: bytes, num: int = 0, timeout: int = 5) -> Optional[List[bytes]]:

        # Increment the request count prior to writing to serial bus.
        await self._update_request_count(increment=True)

        async with asyncio.timeout(timeout):
            resp: Optional[List[bytes]] = None
            async with self._write_read_lock:
                await self._write_line(data=data)

                if num > 0:
                    resp = await self._read_lines(num=num)

        await self._update_request_count(increment=False)

        return resp


if __name__ == "__main__":

    async def print_count(s: SerialClient):
        while True:
            print(s._request_count)
            await asyncio.sleep(0.2)

    async def spam_request(s: SerialClient):
        while True:
            await s.write_read_lines(data=b"Hi everyone!")
            await asyncio.sleep(0.023)

    async def virtual_port_test(loop: asyncio.AbstractEventLoop):
        # COM101 is a virtual serial port bridged to COM102
        s = SerialClient(url="COM101", baudrate=115200, timeout=5, eol=b"\r")
        await s.open()

        task = asyncio.create_task(print_count(s=s))
        task1 = asyncio.create_task(spam_request(s=s))
        task2 = asyncio.create_task(spam_request(s=s))
        task3 = asyncio.create_task(spam_request(s=s))

        # await spam_request(s=s)

        # try:
        #     resp = await s.write_read_lines(data=b'Hello World!', num=2, timeout=5)
        #     logger.success(resp)
        # except Exception as err:
        #     logger.exception(err)
        #     loop.stop()

    async def amain(loop: asyncio.AbstractEventLoop):
        await virtual_port_test(loop)

    loop = asyncio.get_event_loop()
    asyncio.ensure_future(amain(loop))
    loop.run_forever()
