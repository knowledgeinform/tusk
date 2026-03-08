from pydantic import BaseModel, Field
from typing import Union, Dict, Tuple, List, Mapping, ClassVar, Optional
import os, sys
sys.path.insert(0, os.getcwd())

from models.device_models.device_models_top import Py_Device
from models.api_models.api_model_class import API_Model_Class

api_path = "/api"


# register_devices function
Func_RegisterTEC_API = API_Model_Class(
    func_path=api_path + "/tec/register_devices", param=Py_Device, call_type="POST"
)


class Py_TEC_Status(BaseModel):
    com_port: str
    serial_num: str
    enabled: bool
    current_temp: Union[int, float]
    loop_status: int
    # target_temp: Union[int, float]
    temp_ramp_rate: Union[int, float]

    fan_channel_1_enabled: Optional[bool] = None
    fan_channel_2_enabled: Optional[bool] = None


Func_TEC_Status_API = API_Model_Class(
    func_path=api_path + "/tec/status", param=Py_TEC_Status, call_type="GET"
)


# set_temperature_profile function
class Py_SetTempProfile_Param(BaseModel):
    alias: str
    ramp_rate: Union[int, float]


Func_SetTempProfile_API = API_Model_Class(
    func_path=api_path + "/tec/set_temperature_profile",
    param=Py_SetTempProfile_Param,
    call_type="POST",
)


# set_temperature_hold function
class Py_SetTempHold_Param(BaseModel):
    alias: str
    target_temp: Union[int, float]
    hold_time: int
    overshoot_temp: Optional[float] = Field(default=None)
    overshoot_delay: Optional[Union[int,float]] = Field(default=None)

Func_SetTempHold_API = API_Model_Class(
    func_path=api_path + "/tec/set_temperature_hold",
    param=Py_SetTempHold_Param,
    call_type="POST",
)


# toggle TEC function
class Py_Toggle_TEC_Param(BaseModel):
    alias: str
    enable: bool


Func_Toggle_TEC_API = API_Model_Class(
    func_path=api_path + "/tec/toggle_TEC", param=Py_Toggle_TEC_Param, call_type="POST"
)


class Py_Toggle_Fan_Param(BaseModel):
    alias: str
    channel: int
    enable: bool


Func_Toggle_Fan_API = API_Model_Class(
    func_path=api_path + "/tec/toggle_fan",
    param=Py_Toggle_Fan_Param,
    call_type="POST",
)


TEC_Register = Func_RegisterTEC_API
TEC_Status = Func_TEC_Status_API

TEC_API_Dict = {
    "SET_TEMP_PROFILE": Func_SetTempProfile_API,
    "SET_TEMP_HOLD": Func_SetTempHold_API,
    "TOGGLE_TEC": Func_Toggle_TEC_API,
    "TOGGLE_FAN": Func_Toggle_Fan_API,
}


if __name__ == "__main__":
    test = Py_SetTempHold_Param(alias="hi", target_temp=10, hold_time=10, overshoot_temp=100,overshoot_delay=10)
    print(test)