import serial.tools.list_ports
import asyncio
from collections.abc import Coroutine
import time

import sys
from typing import Optional, Union, List

from serial.tools.list_ports_common import ListPortInfo

from loguru import logger


class PortRouter:
    def __init__(
        self,
        serial_number: Optional[str] = None,
        pid: Optional[str] = None,
        vid: Optional[str] = None,
    ) -> None:

        # Check what was passed in
        self._port = None
        if isinstance(serial_number, str):
            self._serial_number = serial_number
        if isinstance(pid, str):
            self._pid = pid
        if isinstance(vid, str):
            self._vid = vid

        # First check if any device macthes serial_num, pid, and vid
        field_list = self._return_fields()
        check_all = self._search_fields(field_list)

        if len(check_all) == 0:
            # If not, check if any device matches serial_num
            logger.debug(f"Did not find device matching all fields: {field_list}.")

            check_serial: List[ListPortInfo] = []
            if isinstance(self._serial_number, str):
                check_serial = self._search_fields([self._serial_number])

                if len(check_serial) > 1:
                    devices = [d.hwid for d in check_serial]
                    logger.warning(f"Multiple devices share the same serial number: {devices}")
                elif len(check_serial) == 1:
                    d = check_serial[0]
                    self._port = d.device
                    self._serial_number = d.serial_number
                    self._pid = hex(d.pid)[2:]
                    self._vid = hex(d.vid)[2:]
                    logger.success(
                        f"Found device at {self._port} using serial_number: serial_number={self._serial_number}, pid={self._pid}, and vid={self._vid}!"
                    )
                else:
                    logger.warning(f"No devices found using serial_number={self._serial_number}!")
            else:
                logger.warning("No serial number provided, no devices found!")
        elif len(check_all) == 1:
            d = check_all[0]
            self._port = d.device
            self._serial_number = d.serial_number
            self._pid = hex(d.pid)[2:]
            self._vid = hex(d.vid)[2:]
            logger.success(
                f"Found device at {self._port} using serial_number, pid, and vid: serial_number={self._serial_number}, pid={self._pid}, and vid={self._vid}!"
            )
        else:
            devices = [d.hwid for d in check_all]
            logger.warning(f"Multiple devices share the same serial number: {devices}")

    def _return_fields(self) -> List[str]:
        l = []
        if hasattr(self, "_serial_number"):
            l.append(self._serial_number)
        if hasattr(self, "_pid"):
            l.append(self._pid)
        if hasattr(self, "_vid"):
            l.append(self._vid)
        return l

    def _search_fields(self, fields: List[str]) -> List[ListPortInfo]:
        # regex expression to pass to .grep to search for field
        r = ""
        for field in fields:
            r = r + f"(?=.*{field})"
        deviceList_iter = serial.tools.list_ports.grep(r)
        devices: List[serial.tools.list_ports_common.ListPortInfo] = [d for d in deviceList_iter]  # type:ignore
        return devices

    @property
    def port(self):
        return self._port

    @property
    def serial_number(self):
        if hasattr(self, "_serial_number"):
            return self._serial_number
        else:
            return None

    @property
    def pid(self):
        if hasattr(self, "_pid"):
            return self._pid
        else:
            return None

    @property
    def vid(self):
        if hasattr(self, "_vid"):
            return self._vid
        else:
            return None


if __name__ == "__main__":

    # PortRouter(serial_number="0001", pid="EA60", vid="10C4")
    PortRouter(serial_number="0001")
