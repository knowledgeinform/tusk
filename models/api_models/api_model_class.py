from typing import Type, Literal, Any, Union
from pydantic import BaseModel, ConfigDict
from enum import Enum, auto


class API_Model_Class:

    def __init__(
        self, call_type: Literal["GET", "POST"], func_path: str, param: Type[BaseModel]
    ) -> None:
        self.call_type: Literal["GET", "POST"] = call_type
        self.func_path = func_path
        self.param = param

    def __repr__(self) -> str:
        return f"{type(self.param)}:{self.param}"


class Py_API_Model_Class(BaseModel):
    call_type: Literal["GET", "POST"]
    func_path: str
    param: Any


class API_Model_Validated_Instance:

    def __init__(
        self, call_type: Literal["GET", "POST"], data_json: str, func_path: str = None
    ) -> None:
        self.call_type: Literal["GET", "POST"] = call_type
        self.func_path = func_path
        self.data_json = data_json

    def __repr__(self) -> str:
        return f"{self.func_path}:{self.data_json}"


class MacroState(Enum):
    IDLE = auto()
    ACTIVE = auto()
    ERROR = auto()
    DONE = auto()


class API_Response_GetStatus(BaseModel):
    """Response from the GetStatus macro from the TuskNode Macro Service.

    Attributes:
        state: MacroState ENUM[IDLE, ACTIVE, ERROR, DONE]
        macro: Union[str, None]
        error: Union[str, None]
    """

    model_config = ConfigDict(arbitrary_types_allowed=True, use_enum_values=True)

    state: MacroState
    macro: Union[str, None]
    error: Union[str, None]

    def __repr__(self) -> str:
        return f"state: {self.state.name}, macro: {self.macro}, error: {self.error}"
