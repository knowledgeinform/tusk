from httpx import AsyncClient, Response
import asyncio
from typing import Union, Dict, List, Any
from _collections_abc import Coroutine
from collections import deque
import json
from fastapi import status

# for testing
import os, sys

sys.path.insert(0, os.getcwd())
from models.api_models.sample_processing_api_models import uProcess_API_Dict as SPA
from fastapi import UploadFile

from tusk_scheduler.src.services import config_service as CS
from tusk_scheduler.src.services.scheduler_macro_service import MacroUpdate_Module

from models.top_config_models import Py_Field_ModuleSystem
from models.api_models.api_macro_helpers import (
    API_Macro_Helper_Validated_Instance,
    macroHelper_API_Dict,
    Py_MacroSleep,
    Py_MacroLog,
    Py_MacroUpdate,
)
from models.api_models.api_model_class import (
    API_Model_Validated_Instance,
    API_Response_GetStatus,
    MacroState,
    API_Model_Class,
)
from local_lib.utils.task_tracking import TaskManager

from loguru import logger
import loguru
from tusk_scheduler.src.services.scheduler_logger_service import (
    scheduler_logger_manager,
    LOG_LEVELS,
)


# ~~~~~~~~~~~~~~~~~~~ ModuleSession Class ~~~~~~~~~~~~~~~~~~


class NodeHTTPMacroError(Exception): ...


class NodeHardwareMacroError(Exception): ...


class ModuleSession:

    def __init__(
        self, module: Py_Field_ModuleSystem, macro_desc: Dict[str, str]
    ) -> None:
        self._ip_addr: str = module.ip_addr
        self._ip_port: int = module.ip_port
        self._module_name: str = module.module_name
        self._module_id: str = module.module_id
        self._module_config_file: str = module.module_config_file
        self._base_url: str = "http://" + str(self._ip_addr) + ":" + str(self._ip_port)

        self._task_manager = TaskManager(
            name=f"ModuleSession_{self._module_name}_{self._module_id}"
        )
        self._status: API_Response_GetStatus

        self._module_macro_description = macro_desc
        self._macro_update = MacroUpdate_Module(module_macro_description=macro_desc)

        self._device_status: Dict[str, Any] = {}
        self._device_status_lock = asyncio.Lock()

        self._logger_context = f"<yellow>{self._module_name}</yellow> "

        self._converted_macro_dict: Dict[
            str,
            List[
                Union[API_Model_Validated_Instance, API_Macro_Helper_Validated_Instance]
            ],
        ]
        # self._macro_protocols: Dict[str, deque[Coroutine]] = {}

        self._active_macro: deque[Coroutine]
        self._active_macro_flag = False
        self._active_macro_flag_lock = asyncio.Lock()

        self._active_coro_future = None

    # Getters
    def get_ip_addr(self) -> str:
        return self._ip_addr

    def get_ip_port(self) -> int:
        return self._ip_port

    def get_module_name(self) -> str:
        return self._module_name

    def get_module_id(self) -> str:
        return self._module_id

    def get_module_config_file(self) -> str:
        return self._module_config_file

    def get_base_url(self) -> str:
        return self._base_url

    def log_resp(self, req_path: str, resp: Response) -> None:
        msg = (
            self._logger_context
            + req_path
            + " <magenta>resp: </magenta>"
            + str(resp.status_code)
            + " | <w>"
            + resp.read().decode()
            + "</w>"
        )
        logger.opt(ansi=True).trace(msg)

    def store_converted_macro_dict(
        self,
        converted_macro_dict: Dict[
            str,
            List[
                Union[API_Model_Validated_Instance, API_Macro_Helper_Validated_Instance]
            ],
        ],
    ):
        self._converted_macro_dict = converted_macro_dict

    def _create_macro_protocol(self, macro_num: str):
        macro: List[
            Union[API_Model_Validated_Instance, API_Macro_Helper_Validated_Instance]
        ] = self._converted_macro_dict[macro_num]
        # print(macro)
        # self._macro_protocols[macro_num] = deque()
        self._active_macro = deque()
        for line in macro:
            coro = None
            if isinstance(line, API_Macro_Helper_Validated_Instance):
                if type(line.param) == macroHelper_API_Dict["MACRO_LOG"].param:
                    param: Py_MacroLog = line.param
                    coro = self.log_macro_msg(msg=param.msg)
                    self._active_macro.append(coro)
                elif type(line.param) == macroHelper_API_Dict["MACRO_SLEEP"].param:
                    param: Py_MacroSleep = line.param
                    coro = self.macro_sleep(time=param.time)
                    self._active_macro.append(coro)
                elif type(line.param) == macroHelper_API_Dict["MACRO_PAUSE"].param:
                    coro = self.pause_macro_task()
                    self._active_macro.append(coro)
                elif type(line.param) == Py_MacroUpdate:
                    coro = self._macro_update.coro_factory(obj=line)
                    self._active_macro.append(coro)
            elif isinstance(line, API_Model_Validated_Instance):
                if line.call_type == "GET":
                    coro = self.get(rel_path=line.func_path)
                    self._active_macro.append(coro)
                elif line.call_type == "POST":
                    coro = self.post(rel_path=line.func_path, data=line.data_json)
                    self._active_macro.append(coro)

        # print(self._active_macro)

    def _clear_macro_protocol(self):
        for _ in range(len(self._active_macro)):
            self._active_macro.popleft().close()

    async def async_init(self):

        await self._task_manager.a_init()

        await self._task_manager.schedule_task(
            key="get_status_task", coro=self._get_status_task()
        )

        await self._task_manager.schedule_task(
            key="get_logger_task", coro=self._get_logger_task()
        )

    async def ping(self) -> Coroutine:
        async with AsyncClient(base_url=self._base_url) as ac:
            resp = await ac.get(url="/")

        self.log_resp(req_path=self._base_url, resp=resp)

    async def clear_macro_err(self) -> str:
        async with AsyncClient(base_url=self._base_url) as ac:
            resp = await ac.get(url="/api/macro/clear_error")
            err = resp.read().decode()

        logger.opt(colors=True).warning(
            self._logger_context + f"Cleared Macro Error: \n{err}"
        )

        return err

    async def _get_status_task(self) -> Coroutine:
        async with AsyncClient(base_url=self._base_url) as ac:
            while True:
                resp = await ac.get(url="/api/macro/get_status")
                self._status = API_Response_GetStatus(**json.loads(resp.read()))
                await asyncio.sleep(0.1)

    async def _get_logger_task(self) -> Coroutine:
        async with AsyncClient(base_url=self._base_url) as ac:
            while True:
                resp = await ac.post(url="/api/logger/get_buffer")
                resp = json.loads(resp.read())
                if len(resp) > 0:
                    for rec in resp:
                        rec_des = json.loads(rec)
                        scheduler_logger_manager.node_log(
                            message_dict=rec_des,
                            module_name=self._module_name,
                            module_id=self._module_id,
                        )

                await asyncio.sleep(0.25)

    async def _get_device_status_task(
        self, device_key: str, api_model: API_Model_Class
    ) -> Coroutine:
        async with AsyncClient(base_url=self._base_url) as ac:
            while True:
                resp = await ac.get(url=api_model.func_path)
                resp = json.loads(resp.read())
                async with self._device_status_lock:
                    self._device_status[device_key] = resp

                await asyncio.sleep(1)

    async def schedule_device_status_task(
        self, device_key: str, api_model: API_Model_Class
    ):
        coro_key = f"device_{device_key}_status_task"
        coro = self._get_device_status_task(device_key=device_key, api_model=api_model)
        await self._task_manager.schedule_task(key=coro_key, coro=coro)

    def get_device_status_dict(self) -> Dict[str, Any]:
        return self._device_status

    def get_macro_status_dict(self) -> Dict:
        status = self._status.model_copy()
        status.state = MacroState(status.state).name
        return status

    def get_session_status_dict(self) -> Dict:
        session_dict = {"scheduler_macro": {}}
        session_dict["scheduler_macro"]["active"] = self._active_macro_flag
        session_dict["scheduler_macro"].update(self._macro_update.get_state())
        session_dict["node_macro"] = self.get_macro_status_dict()
        session_dict["devices"] = self.get_device_status_dict()
        return session_dict

    def get_status(self) -> str:
        return self._status.__repr__()

    async def a_register_device(
        self, service_name: str, model: API_Model_Class, data: str
    ):
        try:
            logger.info(self._logger_context + f" Registering device = {service_name} --> START!")
            await self._set_active_macro_flag(state=False)

            res = await self.post(rel_path=model.func_path, data=data)

            if isinstance(res, Response):
                if res.status_code != status.HTTP_202_ACCEPTED:
                    raise NodeHTTPMacroError(
                        f"Module {self._module_id} has not succesfully accepted http macro api call. Error: "
                    )

        except Exception as err:
            logger.error(
                f"{self._logger_context} Error registering device: {service_name}"
            )

        await asyncio.sleep(1.0)

        while self._macro_state_check():

            if self._status.state == MacroState.ERROR:
                raise NodeHardwareMacroError(
                    self._logger_context + f"{self._status.error}"
                )
                
            await asyncio.sleep(0.5)

        # macro_state = await self._get_active_macro_flag()
        # if not macro_state:
        #     while True:
        #         macro_state = await self._get_active_macro_flag()
        #         if macro_state:
        #             break
        #         else:
        #             await asyncio.sleep(0.1)
        

        await self._set_active_macro_flag(state=False)
        
        logger.info(self._logger_context + f" Registering device = {service_name} --> STOP!")

    async def macro_clear_error(self):
        async with AsyncClient(base_url=self._base_url) as ac:
            resp = await ac.post(url="/api/macro/clear_error")
            return resp

    async def a_set_logger_level(self, level: LOG_LEVELS):
        async with AsyncClient(base_url=self._base_url) as ac:
            resp = await ac.post(url="/api/logger/set_level", data=level)
            return resp

    async def post(self, rel_path: str, data) -> Response:
        async with AsyncClient(base_url=self._base_url) as ac:
            logger.opt(ansi=True).trace(
                self._logger_context
                + " "
                + rel_path
                + f" <magenta>Post data:</magenta> <w>{data}</w>"
            )
            resp = await ac.post(url=rel_path, data=data)

        data = resp.read()
        # print(data)
        self.log_resp(req_path=self._base_url + rel_path, resp=resp)

        return resp

    async def get(self, rel_path: str) -> Response:
        async with AsyncClient(base_url=self._base_url + rel_path) as ac:
            resp = await ac.get(url=rel_path)

        data = resp.read()
        # print(data)
        self.log_resp(req_path=self._base_url + rel_path, resp=resp)

        return resp

    async def log_macro_msg(self, msg: str) -> Coroutine:
        msg = self._logger_context + self._base_url + "| MACRO MSG: " + msg
        logger.opt(colors=True).success(msg)

    async def macro_sleep(self, time: Union[int, float]) -> Coroutine:
        msg = self._logger_context + self._base_url + f"| MACRO SLEEP Start: {time}"
        logger.opt(colors=True).info(msg)
        await asyncio.sleep(time)
        msg = self._logger_context + self._base_url + f"| MACRO SLEEP End: {time}"
        logger.opt(colors=True).info(msg)

    def _macro_state_check(self) -> bool:

        match self._status.state:

            case MacroState.IDLE.value:
                # Should not get stuck in loop
                logger.trace("Macro_state: IDLE, False")
                return False
            case MacroState.DONE.value:
                # Should not get stuck in loop
                logger.trace("Macro_state: DONE, False")
                return False
            case MacroState.ERROR.value:
                # Should enter loop and then log the error and raise exception
                logger.trace("Macro_state: ERROR, True")
                return True
            case MacroState.ACTIVE.value:
                # Should remain in loop
                logger.trace("Macro_state: ACTIVE, True")
                return True

            case _:
                logger.warning(
                    f"Macro_state: {self._status.state.value}, not actual state"
                )
                return True

    async def _get_active_macro_flag(self) -> bool:
        async with self._active_macro_flag_lock:
            return self._active_macro_flag

    async def _set_active_macro_flag(self, state: bool):
        async with self._active_macro_flag_lock:
            self._active_macro_flag = state

    async def _run_macro_task(self, macro_num: str) -> Coroutine:
        self._create_macro_protocol(macro_num=macro_num)

        await self._set_active_macro_flag(state=True)

        for _ in range(len(self._active_macro)):
            # Get coroutine from queue and await completion. Save reference to response in resp var.
            resp = await self._active_macro.popleft()

            if isinstance(resp, Response):
                if resp.status_code != status.HTTP_202_ACCEPTED:
                    # Have to delete reference to task to catch exception!
                    data = resp
                    raise NodeHTTPMacroError(
                        f"Module {self._module_id} has not succesfully accepted http macro api call. Error: "
                    )

            await asyncio.sleep(
                0.5
            )  # crucial, allow for macro state to update in TuskNode and propogate through TuskScheduler get_status HTTP call

            while self._macro_state_check():

                if self._status.state == MacroState.ERROR:

                    raise NodeHardwareMacroError(f"{self._status.error}")

                await asyncio.sleep(0.5)

            macro_state = await self._get_active_macro_flag()
            if not macro_state:
                while True:
                    macro_state = await self._get_active_macro_flag()
                    if macro_state:
                        break
                    else:
                        await asyncio.sleep(0.1)

        # Full macro has completed
        await self._set_active_macro_flag(state=False)
        logger.debug(f"Macro {macro_num} has completed execution!")

    async def pause_macro_task(self):
        await self._set_active_macro_flag(state=False)
        logger.opt(colors=True).warning(
            self._logger_context + f" Pausing macro execution!"
        )

    async def resume_macro_task(self):
        await self._set_active_macro_flag(state=True)
        logger.opt(colors=True).warning(
            self._logger_context + f" Resuming macro execution!"
        )

    async def _check_run_macro_task(self) -> bool:
        tasks = await self._task_manager.list_tasks()
        if "run_macro_task" in tasks:
            task_state = self._task_manager._tasks["run_macro_task"].done()
            logger.opt(colors=True).debug(
                self._logger_context + f"run_macro_task DONE: {task_state}"
            )
            return True
        else:
            return False

    async def clear_macro_task(self) -> bool:
        if await self._check_run_macro_task():
            logger.opt(colors=True).warning(
                self._logger_context
                + f"Cancelling current macro: {self._macro_update._macro_list[0]._macro_num}."
            )
            self._clear_macro_protocol()
            self._macro_update.reset()
            await self._task_manager.cancel_task(key="run_macro_task")
            return True

        else:
            return False

    async def schedule_macro_task(self, macro_num: str):
        if await self.clear_macro_task():
            logger.warning(
                self._logger_context
                + f"Running new macro: {macro_num} after previous cancellation!"
            )

        await self._task_manager.schedule_task(
            key="run_macro_task", coro=self._run_macro_task(macro_num=macro_num)
        )


# ~~~~~~~~~~~~~~~~~~~ SessionManager Class ~~~~~~~~~~~~~~~~~~


class SessionManager:
    """The SessionManager class follows the singleton pattern; instantiating the class will return a reference
    to the same class instance.

    The SessionManager class is responsible for the following:
        -Handle HTTP transactions with modules\n
        -Handle device registration of modules\n
        -Track current state of module\n

    """

    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(SessionManager, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:

        if not hasattr(self, "initialized"):
            self._sessions: Dict[int, ModuleSession] = {}
            self._active_macro: bool = False
            self._session_status = {}

        self.initialized = True

    async def async_init(
        self,
        system_modules: Dict[int, Py_Field_ModuleSystem] = None,
        module_macro_desc: Dict[int, Dict[str, str]] = None,
    ):
        if not self._active_macro:
            for module_id in system_modules.keys():
                await self._add_session(
                    module=system_modules[module_id],
                    macro_descriptions=module_macro_desc[module_id],
                )
                logger.success(f"Loaded session settings for module: {module_id}")
        else:
            raise Exception(
                "Macros are active. All macros must be stopped before system reinitialization."
            )

    async def _add_session(
        self,
        module: Py_Field_ModuleSystem,
        macro_descriptions: Dict[int, Dict[str, str]],
    ):
        try:
            self._sessions[module.module_id] = ModuleSession(
                module=module, macro_desc=macro_descriptions
            )
            await self._ping_module(module.module_id)
            await self._sessions[module.module_id].async_init()
        except Exception as err:
            logger.exception(
                f"Cannot connect to module: {module.module_id}, removing from stored sessions. Error: {err}"
            )
            self._remove_session(module.module_id)

    def _remove_session(self, module_id: int):
        if module_id in self._sessions.keys():
            self._sessions.pop(module_id)
            logger.info(f"Removed module session: {module_id}!")
        else:
            logger.info(
                f"Attempted to remove module with module_id={module_id}. This is not a valid session."
            )

    def _clear_session(self):
        for module_id in self._sessions.keys():
            self._remove_session(module_id=module_id)

    async def _ping_module(self, module_id: int):
        await self._sessions[module_id].ping()
        logger.info(f"Succesfully pinged module {module_id}.")

    async def _ping_all(self):
        ping_coros = []
        for module_id in self._sessions.keys():
            ping_coros.append(self._sessions[module_id].ping())

        await asyncio.gather(*ping_coros)

    def get_status_all(self) -> Dict[int, Union[str, None]]:
        status_dict: Dict[int, Union[str, None]] = {}
        for module_id in self._sessions.keys():
            status_dict[module_id] = self._sessions[module_id].get_status()

        return status_dict

    def get_session_status(self) -> Dict[str, Any]:
        session_dict = {}
        for module_id in self._sessions.keys():
            session_dict[module_id] = self.get_session(
                module_id=module_id
            ).get_session_status_dict()

        self._session_status = session_dict
        return self._session_status

    def store_converted_macro_dict(
        self,
        module_id: int,
        converted_macro_dict: Dict[
            str,
            List[
                Union[API_Model_Validated_Instance, API_Macro_Helper_Validated_Instance]
            ],
        ],
    ):
        self._sessions[module_id].store_converted_macro_dict(converted_macro_dict)

    async def run_macro(self, module_id: int, macro_num: str):
        await self._sessions[module_id].schedule_macro_task(macro_num)

    async def stop_macro(self, module_id: int):
        await self._sessions[module_id].stop_macro()

    async def stop_all_macros(self):
        stop_coros = []
        for module_id in self._sessions.keys():
            stop_coros.append(self._sessions[module_id].stop_macro())

        await asyncio.gather(*stop_coros)

    def get_session(self, module_id: int) -> ModuleSession:
        return self._sessions[module_id]

    def get_session_ids(self) -> List[int]:
        return self._sessions.keys()


if __name__ == "__main__":

    # async def main_temp():
    #     fms1 = Py_Field_ModuleSystem(module_name="TestingModuleSession",
    #                         module_id= 1,
    #                         ip_addr="127.0.0.1",
    #                         ip_port=8001,
    #                         description="Hello World!",
    #                         module_config_file="test.toml")

    #     fms2 = Py_Field_ModuleSystem(module_name="TestingModuleSession",
    #                         module_id= 2,
    #                         ip_addr="127.0.0.1",
    #                         ip_port=8002,
    #                         description="Hello World!",
    #                         module_config_file="test.toml")

    #     modules = {1: fms1, 2: fms2}

    #     sm = SessionManager()
    #     await sm.async_init(modules)

    #     CM = CS.ConfigManager()
    #     with open("./config_master/module_config_ex.toml", "rb") as f:
    #         f_UploadFile = UploadFile(file=f,
    #                         filename="module_config_ex.toml")

    #         await CM.add(f= f_UploadFile, type="Module")

    #     sm.create_macro_protocol(module_id=1, converted_macro_dict=CM._cached_configs["module_config_ex.toml"].get_macros())
    #     sm.create_macro_protocol(module_id=2, converted_macro_dict=CM._cached_configs["module_config_ex.toml"].get_macros())

    #     await sm._ping_all()

    #     await sm.run_macro(1, "M0")

    #     await sm.run_macro(2, "M1")

    #     # model = SPA["SET_SYRINGE_FLOWRATE"]
    #     # data = model.param(syrSelect="S1", flowrate = 2800)
    #     # await ms.post(rel_path= model.func_path, data= data.model_dump_json())

    # asyncio.run(main_temp())

    pass
