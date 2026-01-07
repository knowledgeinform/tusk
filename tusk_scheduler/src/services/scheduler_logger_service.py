from __future__ import annotations

from loguru import logger
import loguru
import sys
from typing import Literal


LOG_LEVELS = Literal[
    "TRACE", "DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"
]

# def tusk_scheduler_logs_filter(record: loguru.Record) -> bool:
#     name = record["name"].split(sep=".")
#     if "scheduler_logger_service" in name:
#         return False
#     else:
#         return True

# def tusk_node_logs_filter(record: loguru.Record) -> bool:
#     return (not tusk_scheduler_logs_filter(record= record))


# logger.remove()
# main_logger_sink = logger.add(sys.stderr, level= "TRACE", filter= tusk_scheduler_logs_filter)

# node_format = "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <level>{message}</level>"
# node_logger_sink = logger.add(sys.stderr, level= "TRACE", colorize= True, filter= tusk_node_logs_filter, format=node_format)

# def node_log(message_dict: dict, module_name: str, module_id: str):
#     rec: loguru.Record = message_dict["record"]
#     msg = f"<n><u><m>{module_name} [{module_id}]</m></u></n> | <cyan>{rec['name']}</cyan>:<cyan>{rec['function']}</cyan>:<cyan>{rec['line']}</cyan> - <level>{rec['message']}</level>"
#     logger.opt(colors=True).log(rec["level"]["name"], msg)


def tusk_scheduler_logs_filter(record: loguru.Record) -> bool:
    name = record["name"].split(sep=".")
    print(name)
    if "scheduler_logger_service" in name:
        return False
    else:
        return True


class SchedulerLoggerManager:

    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(SchedulerLoggerManager, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:

        if not hasattr(self, "initialized"):
            self._main_logger_sink: int
            self._main_level: LOG_LEVELS = "DEBUG"

            self._node_logger_sink: int
            self._node_level: LOG_LEVELS = "DEBUG"
            self._node_format = "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <level>{message}</level>"
            # self._node_format = "<level>{level: <8}</level> | <level>{message}</level>"

            self._init_loggers()

        self.initialized = True

    def _tusk_scheduler_logs_filter(self, record: loguru.Record) -> bool:
        name = record["name"].split(sep=".")
        if "scheduler_logger_service" in name:
            return False
        else:
            return True

    def _tusk_node_logs_filter(self, record: loguru.Record) -> bool:
        name = record["name"].split(sep=".")
        if "scheduler_logger_service" in name:
            return True
        else:
            return False

    def _init_loggers(self):
        logger.remove()

        self._main_logger_sink = logger.add(
            sys.stderr,
            level=self._main_level,
            colorize=True,
            filter=self._tusk_scheduler_logs_filter,
        )

        self._node_logger_sink = logger.add(
            sys.stderr,
            level=self._node_level,
            colorize=True,
            filter=self._tusk_node_logs_filter,
            format=str(self._node_format),
        )

    def set_levels(self, main_level: LOG_LEVELS, node_level: LOG_LEVELS):
        self._main_level = main_level
        self._node_level = node_level

        self._init_loggers()

    def node_log(self, message_dict: dict, module_name: str, module_id: str):
        rec: loguru.Record = message_dict["record"]
        msg = f"<n><u><m>{module_name} [{module_id}]</m></u></n> | <cyan>{rec['name']}</cyan>:<cyan>{rec['function']}</cyan>:<cyan>{rec['line']}</cyan> - <level>{rec['message']}</level>"
        # msg = f"<n><u><m>{module_name} [{module_id}]</m></u></n> | <level>{rec['message']}</level>"
        logger.opt(colors=True).log(rec["level"]["name"], msg)


scheduler_logger_manager = SchedulerLoggerManager()
