from typing import Dict, Optional, Mapping
from loguru import logger
import asyncio


from tusk_node.src.hardware.sequencer_driver import SequencerDriver
from models.device_models.device_models_top import Py_Device
from models.device_models.sequencer_models import Py_Sequencer
from models.api_models.sequencer_api_models import Py_Sequencer_Status
from local_lib.utils.task_tracking import TaskManager


class SequencerAliasError(Exception): ...


class SequencerManager:
    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(SequencerManager, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:
        if not hasattr(self, "initialized"):
            self._seq_dict: Dict[str, SequencerDriver] = {}
            self._seq_models: Dict[str, Py_Sequencer] = {}
            self._status: Dict[str, Py_Sequencer_Status] = {}

            self._logger_context = f"{__class__.__name__} | "
            self._tm = TaskManager(name=__class__.__name__)

            self.initialized = True

    async def _a_register_seq(self, alias: str, model: Py_Sequencer):
        seq: SequencerDriver
        if alias in self._seq_dict.keys():
            raise SequencerAliasError(
                self._logger_context + f"Alias: {alias} is not unique!"
            )
        else:
            seq = SequencerDriver(alias=alias, config=model)
            self._seq_dict[alias] = seq
            self._seq_models[alias] = model

    async def a_register_devices(self, config: Py_Device):
        d = config.sequencer
        try:
            if d is None:
                return

            if len(self._seq_dict.keys()) == 0:
                logger.info(f"{self._logger_context} Registering Sequencer devices!")

                for alias, model in d.items():
                    try:
                        await self._a_register_seq(alias=alias, model=model)
                    except Exception as err:
                        logger.exception(
                            f"{self._logger_context} Exception registering {alias}:\n{err}"
                        )
            else:
                pass
        except Exception as err:
            pass
