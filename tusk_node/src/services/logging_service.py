from __future__ import annotations

import asyncio
from loguru import logger
import loguru
from typing import Literal, List
from copy import deepcopy
import sys

LOG_LEVELS = Literal[
    "TRACE", "DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"
]

LOG_LEVEL_DICT = {
    "TRACE": 5,
    "DEBUG": 10,
    "INFO": 20,
    "SUCCESS": 25,
    "WARNING": 30,
    "ERROR": 40,
    "CRITICAL": 50,
}


class LoggingManager:

    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(LoggingManager, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:
        if not hasattr(self, "initialized"):
            self._buffer: List[loguru.Message] = []
            self._buffer_lock = asyncio.Lock()
            self._size_limit = 500
            self._level: LOG_LEVELS = "DEBUG"
            self._init_loggers()

        self.initialized = True

    def _init_loggers(self):
        logger.remove()

        self._main_logger_sink = logger.add(
            sys.stderr, level=self._level, colorize=True, backtrace=False
        )
        self._coro_logger_sink = logger.add(level=0, sink=self.a_append, serialize=True)

    def get_level(self) -> LOG_LEVELS:
        return self._level

    def set_level(self, level: LOG_LEVELS):
        self._level = level

        self._init_loggers()

    async def a_append(self, message: loguru.Message):
        rec: loguru.Record = message.record
        level: loguru.RecordLevel = rec["level"]
        level_no: int = level.no

        if level_no >= LOG_LEVEL_DICT[self._level]:
            async with self._buffer_lock:
                if len(self._buffer) >= self._size_limit:
                    self._buffer.pop(0)

                self._buffer.append(message)

    async def a_dump(self) -> list[loguru.Message]:
        async with self._buffer_lock:
            buf_copy = deepcopy(self._buffer)
            self._buffer.clear()

            return buf_copy


# ------------------ Configuring Logger Coro Sink ------------------#

logging_manager = LoggingManager()

# async def coro_sink(message: loguru.Message):
#     await logging_manager.a_append(message= message)

# logger.add(sink= coro_sink, serialize= True)
