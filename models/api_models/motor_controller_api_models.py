from pydantic import BaseModel
from typing import Optional

from models.device_models.device_models_top import Py_Device
from models.api_models.api_model_class import API_Model_Class

api_path = "/api"


# register_devices function
Func_RegisterMotorController_API = API_Model_Class(
    func_path=api_path + "/motorcontroller/register_devices",
    param=Py_Device,
    call_type="POST",
)


class Py_MotorController_Status(BaseModel):
    serial_num: str
    fault: bool
    moving: bool
    open_pos: Optional[int]
    close_pos: Optional[int]
    curr_pos: int
    motor_close: Optional[bool]


Func_MotorController_Status_API = API_Model_Class(
    func_path=api_path + "/motorcontroller/status",
    param=Py_MotorController_Status,
    call_type="GET",
)


class Py_MotorController_Home(BaseModel):
    alias: str


Func_MotorController_Home_API = API_Model_Class(
    func_path=api_path + "/motorcontroller/home",
    param=Py_MotorController_Home,
    call_type="POST",
)


class Py_MotorController_Absolute(BaseModel):
    alias: str
    position: int
    speed: Optional[int] = None


Func_MotorController_Absolute_API = API_Model_Class(
    func_path=api_path + "/motorcontroller/absolute",
    param=Py_MotorController_Absolute,
    call_type="POST",
)


class Py_MotorController_MotorClose(BaseModel):
    alias: str
    close: bool


Func_MotorController_MotorClose_API = API_Model_Class(
    func_path=api_path + "/motorcontroller/motor_close",
    param=Py_MotorController_MotorClose,
    call_type="POST",
)

MotorController_Register = Func_RegisterMotorController_API
MotorController_Status = Func_MotorController_Status_API

MotorController_API_Dict = {
    "MOTORCONTROLLER_HOME": Func_MotorController_Home_API,
    "MOTORCONTROLLER_ABSOLUTE": Func_MotorController_Absolute_API,
    "MOTORCONTROLLER_MOTOR_CLOSE": Func_MotorController_MotorClose_API,
}
