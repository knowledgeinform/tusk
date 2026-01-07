from enum import Enum, auto
from typing import Union, Tuple
from pydantic import BaseModel
import asyncio
from _collections_abc import Coroutine

from models.api_models.api_model_class import (
    API_Model_Class,
    MacroState,
    API_Response_GetStatus,
)


class ProceduralMacroIncompleteError(Exception):

    def __init__(self) -> None:
        """Exception raised when attempting to call a procedural macro while the previous procedural macro has\
            not completed. Macro state must be IDLE|DONE. 
        """
        message = f"Attempted procedural macro call has failed because the previous procedural macro call has not completed. MacroState must be IDLE|DONE to start new macro."
        super().__init__(message)


class MacroErrorNotClearedError(Exception):

    def __init__(self) -> None:
        """Exception raised when attempting to call a procedural macro while a macro ERROR has not been cleared."""
        message = f"Attempted procedural macro call has failed because macro error has not been cleared. MacroState must be IDLE|DONE to start new macro."
        super().__init__(message)


class MacroManager:
    """The MacroManager is responsible for tracking the status of the current macro and exposing that information to the
    TuskScheduler. The TuskScheduler relies on this status as a keep-alive when iterating over macro steps to know when
    to make the next api call.

     The MacroManager class is responsible for the following:
         -Tracking status of the currently ACTIVE macro (Enum[IDLE, ACTIVE, ERROR, DONE])\n
         -Resets when a new macro is called (if in ERROR or DONE state)\n
         -Guards against procedural (synchronous/blocking) api calls when in ACTIVE state\n
    """

    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(MacroManager, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:
        if not hasattr(self, "initialized"):
            self._state: MacroState = MacroState.IDLE
            self._macro: Union[str, None] = None
            self._curr_task: asyncio.Task
            self._task_state_tracker: asyncio.Task
            self._error: Union[Exception, None] = None

        self.initialized = True

    def state_idle(self) -> None:
        self._state = MacroState.IDLE

    def state_done(self) -> None:
        self._state = MacroState.DONE

    def state_is_done(self) -> bool:
        if self._state == MacroState.DONE:
            return True
        else:
            return False

    def state_active(self) -> None:
        self._state = MacroState.ACTIVE

    def state_is_active(self) -> bool:
        if self._state == MacroState.ACTIVE:
            return True
        else:
            return False

    def state_error(self, error: Exception) -> None:
        self._state = MacroState.ERROR
        self._error = error

    def state_is_error(self) -> bool:
        if self._state == MacroState.ERROR:
            return True
        else:
            return False

    def set_macro(
        self, macro_obj: API_Model_Class, param: BaseModel, coro: Coroutine
    ) -> None:

        if self._state == MacroState.ACTIVE:
            raise ProceduralMacroIncompleteError()
        elif self._state == MacroState.ERROR:
            raise MacroErrorNotClearedError()
        else:
            self.state_active()
            self._macro = macro_obj.func_path

            self.start_macro_task(coro=coro)

    def start_macro_task(self, coro: Coroutine):

        self._curr_task = asyncio.create_task(coro=coro, name="CURR_MACRO_TASK")
        self._task_state_tracker = asyncio.create_task(
            coro=self.a_track_curr_task(), name="TRACK_CURR_MACRO_TASK"
        )

    async def a_track_curr_task(self):
        while not self._curr_task.done():
            await asyncio.sleep(0.1)

            # break loop if error is detected
            if self.state_is_error():
                break

        # If loop not broken by ERROR state, task is DONE
        err = self._curr_task.exception()
        if isinstance(err, BaseException):
            self.state_error(error=err)
        elif self.state_is_active():
            self.state_done()

    def get_status(self) -> API_Response_GetStatus:
        err = self._error
        if isinstance(err, Exception):
            err = str(err)
        else:
            err = None

        status = API_Response_GetStatus(state=self._state, macro=self._macro, error=err)

        return status

    def clear_error(self) -> Union[str, None]:
        """Clears errors and returns error string.

        Returns:
            Union[str, None]: error string.
        """
        err = self._error
        self.state_idle()

        if isinstance(err, Exception):
            self._error = None
            return str(err)
        else:
            return None
