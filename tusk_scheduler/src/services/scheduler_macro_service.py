from typing import Dict, Optional, List, Callable, Any
import time
from datetime import timedelta
from enum import Enum, auto
from _collections_abc import Coroutine


from models.api_models.api_macro_helpers import (
    Py_MacroUpdate,
    API_Macro_Helper_Validated_Instance,
)


class MacroUpdateFactory:
    """Factory class that gives access to methods to insert MACRO UPDATE calls when parsing and converting configuration files into converted macro lists.

    Used in config_service.py for the BaseMacroObj.
    """

    @classmethod
    def _create_macro_update(
        cls,
        update_func: str,
        macro_num: str,
        start: bool = None,
        stop: bool = None,
        iteration: int = None,
        total_iterations: int = None,
        macro_func: str = None,
        param: Optional[Dict] = None,
    ) -> API_Macro_Helper_Validated_Instance:
        """Creates a Py_MacroUpdate object and wraps it in the API_Macro_Helper_Validated_Instance to be compatible with the macro scheduling system. This function should not be called directly
        outside the scope of this class."""
        obj = Py_MacroUpdate(
            macro_num=macro_num,
            start=start,
            stop=stop,
            iteration=iteration,
            total_iteration=total_iterations,
            macro_func=macro_func,
            macro_func_param=param,
        )

        func_path = "macro_update_" + update_func

        return API_Macro_Helper_Validated_Instance(
            param=obj, func_path=func_path, procedural=False
        )

    @classmethod
    def update_start(cls, macro_num: str) -> API_Macro_Helper_Validated_Instance:
        """Appended to _converted_macro_dict[macro_num] at the at the START of a user-defined macro."""
        return cls._create_macro_update(
            update_func="start", macro_num=macro_num, start=True
        )

    @classmethod
    def update_stop(cls, macro_num: str) -> API_Macro_Helper_Validated_Instance:
        """Appended to _converted_macro_dict[macro_num] at the at the STOP of a user-defined macro."""
        return cls._create_macro_update(
            update_func="stop", macro_num=macro_num, stop=True
        )

    @classmethod
    def update_func(
        cls, macro_num: str, macro_func: str, param: Optional[Dict] = None
    ) -> API_Macro_Helper_Validated_Instance:
        """Appended to _converted_macro_dict[macro_num] before each function in a user-defined macro (does not include macro_call/loop)."""
        return cls._create_macro_update(
            update_func="func", macro_num=macro_num, macro_func=macro_func, param=param
        )

    @classmethod
    def update_macro_call(
        cls, macro_num: str, param: Optional[Dict] = None
    ) -> API_Macro_Helper_Validated_Instance:
        """Appended to _converted_macro_dict[macro_num] for each macro_call."""
        return cls._create_macro_update(
            update_func="macro_call",
            macro_num=macro_num,
            macro_func="macro_call",
            iteration=1,
            total_iterations=1,
            param=param,
        )

    @classmethod
    def update_macro_loop(
        cls,
        macro_num: str,
        iteration: int,
        total_iterations: int,
        param: Optional[Dict] = None,
    ) -> API_Macro_Helper_Validated_Instance:
        """Appended to _converted_macro_dict[macro_num] for each macro_loop and used to update loop iteration."""
        return cls._create_macro_update(
            update_func="macro_loop",
            macro_num=macro_num,
            macro_func="macro_loop",
            iteration=iteration,
            total_iterations=total_iterations,
            param=param,
        )

    @classmethod
    def update_reset_iteration(
        cls, macro_num: str
    ) -> API_Macro_Helper_Validated_Instance:
        """Appended to _converted_macro_dict[macro_num] to reset the iteration for the macro."""
        return cls._create_macro_update(
            update_func="reset_iteration",
            macro_num=macro_num,
            macro_func="macro_update",
            iteration=0,
            total_iterations=0,
        )


class MacroUpdate_Tracker:

    def __init__(self, macro_num: str) -> None:
        self._macro_num: str = macro_num

        self._iteration: int = 0
        self._last_iteration: int = 0
        self._total_iteration: int = 0

        self._macro_func: Optional[str] = None
        self._macro_func_param: Optional[Dict] = None

        self._macro_start_time = time.time()
        self._func_start_time = time.time()
        self._macro_time: float = 0
        self._func_time: float = 0

    def __repr__(self) -> str:
        return self.get_state().__repr__()

    def start_func(self, macro_func: str, param: Optional[Dict] = None):
        self._func_start_time = time.time()
        self._macro_func = macro_func
        self._macro_func_param = param

    def set_iteration(self, iteration: int, total_iteration: int):
        self._iteration = iteration
        self._total_iteration = total_iteration

    def get_state(self) -> dict:
        state = {}
        macro_time = time.time() - self._macro_start_time
        func_time = time.time() - self._func_start_time
        state["macro_time"] = timedelta(seconds=macro_time).__str__()

        state["macro_func"] = self._macro_func
        state["macro_func_param"] = self._macro_func_param
        state["func_time"] = timedelta(seconds=func_time).__str__()

        state["child_iteration"] = self._iteration
        state["total_child_iteration"] = self._total_iteration

        return state


class MacroUpdate_Module:

    def __init__(self, module_macro_description: Dict[str, str]) -> None:
        self._macro_list: List[MacroUpdate_Tracker] = []
        self._macro_description: Dict[str, str] = module_macro_description

    def __repr__(self) -> str:
        return self.get_state().__repr__()

    def get_state(self) -> dict:
        state = {"running_macro": {}}
        state["running_macro"]["macro_path"] = ""
        state["running_macro"]["macro_desc"] = {}
        for i, macro in enumerate(self._macro_list):
            if i > 0:
                state["running_macro"]["macro_path"] = (
                    state["running_macro"]["macro_path"] + ":"
                )
            state[macro._macro_num] = macro.get_state()
            state["running_macro"]["macro_path"] = (
                state["running_macro"]["macro_path"] + macro._macro_num
            )
            state["running_macro"]["macro_desc"][macro._macro_num] = (
                self._macro_description[macro._macro_num]
            )
            if i > 0:
                last_macro = self._macro_list[i - 1]
                state["running_macro"]["macro_path"] = (
                    state["running_macro"]["macro_path"]
                    + f"<{last_macro._iteration}/{last_macro._total_iteration}>"
                )

        return state

    def reset(self):
        self._macro_list: List[MacroUpdate_Tracker] = []

    async def _update_start(self, macro_num: str):
        self._macro_list.append(MacroUpdate_Tracker(macro_num=macro_num))

    async def _update_stop(self):
        self._macro_list.pop()

    async def _update_func(self, macro_func: str, param: Optional[dict] = None):
        self._macro_list[-1].start_func(macro_func=macro_func, param=param)

    async def _update_macro_call(self, macro_func: str, param: Optional[dict] = None):
        self._macro_list[-1].start_func(macro_func=macro_func, param=param)
        self._macro_list[-1].set_iteration(iteration=1, total_iteration=1)

    async def _update_macro_loop(
        self,
        macro_func: str,
        iteration: int,
        total_iteration: int,
        param: Optional[dict] = None,
    ):
        self._macro_list[-1].start_func(macro_func=macro_func, param=param)
        self._macro_list[-1].set_iteration(
            iteration=iteration, total_iteration=total_iteration
        )

    async def _update_reset_iteration(self):
        self._macro_list[-1].set_iteration(iteration=0, total_iteration=0)

    def coro_factory(self, obj: API_Macro_Helper_Validated_Instance) -> Coroutine:
        update_func = obj.func_path[13:]
        update_obj: Py_MacroUpdate = obj.param
        match update_func:
            case "start":
                return self._update_start(macro_num=update_obj.macro_num)
            case "stop":
                return self._update_stop()
            case "func":
                return self._update_func(
                    macro_func=update_obj.macro_func, param=update_obj.macro_func_param
                )
            case "macro_call":
                return self._update_macro_call(
                    macro_func=update_obj.macro_func, param=update_obj.macro_func_param
                )
            case "macro_loop":
                return self._update_macro_loop(
                    macro_func=update_obj.macro_func,
                    iteration=update_obj.iteration,
                    total_iteration=update_obj.total_iteration,
                    param=update_obj.macro_func_param,
                )
            case "reset_iteration":
                return self._update_reset_iteration()
            case _:
                raise Exception(
                    f"MacroUpdate_Module does not have valid update function that matchs: {update_func}"
                )
