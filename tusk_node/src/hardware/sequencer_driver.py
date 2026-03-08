from httpx import Response, AsyncClient, codes, TimeoutException, ConnectError
from datetime import datetime
from typing import Optional, Union, Mapping
from enum import Enum
from pydantic import BaseModel, Field
from loguru import logger
import json
import re


import os, sys

sys.path.insert(0, os.getcwd())

from models.device_models.sequencer_models import Py_Sequencer
from models.api_models.sequencer_api_models import Py_Sequencer_Status_Call, Py_RunInfo


class SequencerBaseException(Exception): ...


class SequencerStartError(SequencerBaseException): ...


class SequencerStopError(SequencerBaseException): ...


class Py_Sequencer_Server_Stop(BaseModel):
    host: str = "localhost"


class Py_Sequencer_Server_Start(Py_Sequencer_Server_Stop):
    position: str
    sample_id: str = Field(default="1", serialization_alias="sample-id")
    experiment_group: str = Field(
        default="my_group", serialization_alias="experiment-group"
    )
    experiment_duration: Union[int, float] = Field(
        default=1, serialization_alias="experiment-duration"
    )
    kit: str
    basecalling: bool = False
    fastq: bool = False
    pod5: bool = True
    bam: bool = False


class Py_Sequencer_Server_Start_Resp(BaseModel):
    run_id: str
    position: str
    flow_cell_id: str
    user_specified_flow_cell_id: str


class Py_Sequencer_Server_Status(Py_Sequencer_Server_Stop): ...


class Enum_Sequencer_Run_Info(Enum):
    PROTOCOL_COMPLETED = "PROTOCOL_COMPLETED"
    PROTOCOL_STOPPED_BY_USER = "PROTOCOL_STOPPED_BY_USER"
    PROTOCOL_WAITING_FOR_TEMPERATURE = "PROTOCOL_WAITING_FOR_TEMPERATURE"
    Unknown = "Unknown"


class MinionState:
    def __init__(self) -> None:
        self._busy = False
        self._status: Optional[Py_Sequencer_Status_Call] = None
        self._experiment_group: str = ""
        self._out_file: str = ""
        self._runid: str = ""

    def set_status(self, status: Py_Sequencer_Status_Call):
        self._status = status

    def get_status(self) -> Optional[Py_Sequencer_Status_Call]:
        return self._status

    def get_latest_run_status(self) -> Optional[Py_RunInfo]:
        if self._status is not None:
            for run_info in self._status.sequencing.positions[0].run_infos:
                if len(self._runid) > 0:
                    if run_info.runid == self._runid:
                        return run_info
                else:
                    return run_info
        else:
            return None

    def get_output_path(self) -> str:
        run_info = self.get_latest_run_status()
        if run_info is not None:
            return run_info.output_path
        else:
            raise ValueError(f"Current Run ID not set, no output path!")

    def set_experiment_group(self, experiment_group: str):
        self._experiment_group = experiment_group

    def get_experiment_group(self) -> str:
        return self._experiment_group

    def set_busy(self, busy: bool):
        self._busy = busy

    def get_busy(self) -> bool:
        run_info = self.get_latest_run_status()

        if run_info is not None:
            state = run_info.state
            if (state == Enum_Sequencer_Run_Info.PROTOCOL_COMPLETED.value) or (
                state == Enum_Sequencer_Run_Info.PROTOCOL_STOPPED_BY_USER.value
            ):
                self._busy = False
            else:
                self._busy = True
                logger.warning(f"Sequencer is already busy: {self.get_runid()}")

        return self._busy

    def set_runid(self, id: str):
        self._runid = id

    def get_runid(self) -> str:
        run_info = self.get_latest_run_status()

        if run_info is not None:
            self._runid = run_info.runid

        return self._runid


class BasecallState:
    pass


class SequencerDriver:

    def __init__(self, alias: str, config: Py_Sequencer) -> None:
        self._alias = alias
        self._config = config
        self._base_url = f"http://{config.server_ip_addr}:{str(config.server_ip_port)}"

        self._project_name: str = config.project_name
        self._test_num = 0
        self._experiment_group = ""

        self._logging_context = f"{self.__class__.__name__}_{self._alias} | "

        self._minion = MinionState()

    def _parse_sequencer_server_start_resp(
        self, res: str
    ) -> Py_Sequencer_Server_Start_Resp:
        pattern = re.compile(r"\s*(\w+)=([^\n]*)")

        matches = pattern.findall(res)

        result_dict = {key: value for key, value in matches}

        return Py_Sequencer_Server_Start_Resp(**result_dict)

    def _update_experiment_group(self, test_num: Optional[int]):
        if test_num is None:
            self._test_num = self._test_num + 1
        else:
            self._test_num = test_num

        date_str = datetime.now().date().strftime("%Y%m%d")

        self._experiment_group = f"{date_str}_{self._project_name}_test{self._test_num}"

        self._minion.set_experiment_group(self._experiment_group)

    def get_experiment_group(self):
        return self._experiment_group

    async def a_sequencer_start(
        self,
        test_num: Optional[int] = None,
        duration: Optional[Union[int, float]] = None,
    ):
        if self._minion.get_busy():
            raise SequencerStartError(
                f"Sequencer is already running, run id = {self._minion.get_runid()}"
            )

        self._update_experiment_group(test_num=test_num)
        c = self._config

        if duration is None:
            duration = c.default_duration

        logger.info(
            self._logging_context
            + f"Attempting server START command, duration = {duration}, experiment_group = {self._experiment_group}!"
        )

        data = Py_Sequencer_Server_Start(
            host=c.host,
            position=c.position,
            sample_id=self._experiment_group,
            experiment_group=self._experiment_group,
            experiment_duration=duration,
            kit=c.kit,
        ).model_dump(by_alias=True)
        # print(data)

        succesful = False
        retry = 3
        while (not succesful) and (retry > 0):

            parsed_res: Py_Sequencer_Server_Start_Resp
            try:
                async with AsyncClient(base_url=self._base_url) as ac:
                    res = await ac.post(url="/start", json=data)
                    print(res)
                    if codes.is_success(res.status_code):
                        res_data = await res.aread()
                        decoded_res: Mapping[str, str] = json.loads(res_data)
                        print(decoded_res)
                        unparsed_res = decoded_res.get("output")
                        if unparsed_res is None:
                            raise AttributeError

                        parsed_res = self._parse_sequencer_server_start_resp(
                            unparsed_res
                        )
                        self._minion.set_runid(parsed_res.run_id)

                        succesful = True
                        logger.success(
                            self._logging_context
                            + f"STARTED sequencer. Run ID = {self._minion.get_runid()}"
                        )

                        self._minion.set_busy(True)
                    else:
                        retry = retry - 1
                        logger.warning(
                            self._logging_context
                            + f"Failed to START sequencer, http status code: {res.status_code}. Retry attempts remaining: {retry}"
                        )
            except TimeoutException as err:
                logger.warning(self._logging_context + f"Server START http timeout!")
                retry = retry - 1

            except ConnectError as err:
                retry = retry - 1
                logger.warning(
                    self._logging_context
                    + f"Failed to connect to Sequencer Server. Retry remaining: {retry}!"
                )

            except AttributeError as err:
                retry = 0
                logger.warning(
                    self._logging_context + f"Response format is invalid: {res_data}"
                )

            await asyncio.sleep(3)

        if not succesful:
            raise SequencerStartError(
                self._logging_context + f"Failed to START sequencer!"
            )

    async def a_sequencer_stop(self):
        logger.info(
            self._logging_context
            + f"Attempting server STOP command, experiment_group = {self._experiment_group}!"
        )

        data = Py_Sequencer_Server_Stop(host=self._config.host).model_dump(
            by_alias=True
        )

        succesful = False
        retry = 3
        while (not succesful) and (retry > 0):

            try:
                async with AsyncClient(base_url=self._base_url) as ac:
                    res = await ac.post(url="/stop", json=data)
                    if codes.is_success(res.status_code):
                        res_data = await res.aread()
                        res_data = json.loads(res_data)
                        succesful = True
                        logger.success(
                            self._logging_context
                            + f"STOPPED sequencer. Response =\n{self._minion.get_runid()}"
                        )
                        self._minion.set_busy(False)
                    else:
                        retry = retry - 1
                        logger.warning(
                            self._logging_context
                            + f"Failed to STOP sequencer, http status code: {res.status_code}. Retry attempts remaining: {retry}"
                        )
            except TimeoutException as err:
                logger.warning(self._logging_context + f"Server STOP http timeout!")
                retry = retry - 1

            except ConnectError as err:
                retry = retry - 1
                logger.warning(
                    self._logging_context
                    + f"Failed to connect to Sequencer Server. Retry remaining: {retry}!"
                )

        if not succesful:
            raise SequencerStopError(
                self._logging_context + f"Failed to stop sequencer!"
            )

    async def a_sequencer_status(self):

        data = Py_Sequencer_Server_Status(host=self._config.host).model_dump(
            by_alias=True
        )

        try:
            async with AsyncClient(base_url=self._base_url) as ac:
                res = await ac.post(url="/status", json=data)
                if codes.is_success(res.status_code):
                    res_data = await res.aread()
                    res_data = json.loads(res_data)
                    val_data = Py_Sequencer_Status_Call(**res_data)
                    self._minion.set_status(val_data)

                    logger.info(self._minion.get_latest_run_status())

        except TimeoutException as err:
            logger.warning(self._logging_context + f"Server STATUS http timeout!")

        except ConnectError as err:
            logger.warning(
                self._logging_context
                + f"Failed to connect to Sequencer Server during STATUS!"
            )


if __name__ == "__main__":

    data = Py_Sequencer_Server_Start(
        host="localhost",
        position="MN29068",
        sample_id="my_sample",
        experiment_group="my_group",
        experiment_duration=1,
        kit="SQK-NBD114-24",
    ).model_dump(by_alias=True)

    config = Py_Sequencer(
        project_name="Narwhal",
        server_ip_addr="DILWOTD1-WL3",
        server_ip_port=5870,
        position="MN29068",
        default_duration=1,
        base_call_output="hi",
        kit="SQK-NBD114-24",
    )

    seq = SequencerDriver(alias="SEQ1", config=config)

    logger.remove()
    logger.add(
        sys.stderr, level="DEBUG", colorize=True, backtrace=False, diagnose=False
    )

    async def a_main():
        # await seq.a_sequencer_start(duration=0.05)
        await seq.a_sequencer_status()

        try:
            await seq.a_sequencer_start(duration=0.05)
        except Exception as err:
            logger.exception(err)

        await seq.a_sequencer_status()
        await asyncio.sleep(60)
        await seq.a_sequencer_status()
        await seq.a_sequencer_stop()
        await seq.a_sequencer_status()

    import asyncio

    asyncio.run(a_main())
