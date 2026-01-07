from pydantic import BaseModel, field_validator, model_validator
from typing import Type, Union, Optional, List, Any


class API_Macro_Class:
    def __init__(
        self, param: Type[BaseModel], func_path: str, procedural: bool = True
    ) -> None:
        self.param = param
        self.procedural = procedural
        self.func_path = func_path

    def __repr__(self) -> str:
        return f"{type(self.param)}:{self.param}"


class API_Macro_Helper_Validated_Instance(API_Macro_Class): ...


class Py_MacroCall(BaseModel):
    macro_num: str

    @field_validator("macro_num")
    def validate_toml_path(cls, f: str):
        if f.startswith("M"):
            return f
        else:
            raise ValueError(
                f"Field macro_num must be a valid 'M#' macro number, not {f}!"
            )


class Py_MacroLoop(Py_MacroCall):
    count: int

    @field_validator("count")
    def validate_toml_path(cls, f: str):
        if f >= 0:
            return f
        else:
            raise ValueError(
                f"Field count must be greater than or equal to 0, not {f}!"
            )


class Py_MacroLog(BaseModel):
    msg: str


class Py_MacroSleep(BaseModel):
    time: Union[int, float]


class Py_MacroPause(BaseModel):
    pass


class MacroUpdateStartStopConflict_Error(Exception): ...


class Py_MacroUpdate(BaseModel):
    macro_num: str = ...
    start: Optional[bool] = None
    stop: Optional[bool] = None
    iteration: Optional[int] = ...
    total_iteration: Optional[int] = ...
    macro_func: Optional[str] = None
    macro_func_param: Optional[Any] = None

    @model_validator(mode="after")
    def validate_start_stop(self):
        if self.start and self.stop:
            raise MacroUpdateStartStopConflict_Error(
                f"Py_MacroUpdate cannot have both 'start' and 'stop' fields True: {self.model_dump(exclude_none=True)}"
            )
        else:
            return self


macroHelper_API_Dict = {
    "MACRO_CALL": API_Macro_Class(param=Py_MacroCall, func_path="macro_call"),
    "MACRO_LOOP": API_Macro_Class(param=Py_MacroLoop, func_path="macro_loop"),
    "MACRO_LOG": API_Macro_Class(
        param=Py_MacroLog, func_path="macro_log", procedural=False
    ),
    "MACRO_SLEEP": API_Macro_Class(param=Py_MacroSleep, func_path="macro_sleep"),
    "MACRO_PAUSE": API_Macro_Class(param=Py_MacroPause, func_path="macro_pause"),
}
