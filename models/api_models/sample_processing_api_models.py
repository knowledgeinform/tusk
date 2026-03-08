from pydantic import BaseModel, Field
from typing import Union, Dict, Tuple, List, Mapping, ClassVar, Literal, Optional

from models.device_models.device_models_top import Py_Device
from models.api_models.api_model_class import API_Model_Class

api_path = "/api"


# register_devices function
Func_RegisterDevices_API = API_Model_Class(
    func_path=api_path + "/uprocess/register_devices", param=Py_Device, call_type="POST"
)


# move_fluid function
class Py_MoveFluid_Param(BaseModel):
    syringeSelect: str
    fluid_typeVol: Mapping[str, Union[int, float]]
    output: str
    OC_valve: Optional[List[Tuple]] = Field(default=None)


Func_MoveFluid_API = API_Model_Class(
    func_path=api_path + "/uprocess/move_fluid",
    param=Py_MoveFluid_Param,
    call_type="POST",
)


# set_valves function
class Py_SetValves_Param(BaseModel):
    listTuple: List[Tuple]


Func_SetValves_API = API_Model_Class(
    func_path=api_path + "/uprocess/set_valves",
    param=Py_SetValves_Param,
    call_type="POST",
)


# set_volume function
class Py_SetVolume_Param(BaseModel):
    syrSelect: str
    targetVol: Union[int, float]


Func_SetVolume_API = API_Model_Class(
    func_path=api_path + "/uprocess/set_volume",
    param=Py_SetVolume_Param,
    call_type="POST",
)


# set_syringe_flowrate function
class Py_SetSyringeFlowrate_Param(BaseModel):
    """Function to set flowrate of a uProcess pump.

    Fields:
        syrSelect[str]: alias of selected syringe pump
        flowrate[Union[int, float]]: 50-2800 ul/min
    """

    syrSelect: str
    flowrate: Union[int, float]


Func_SetSyringeFlowrate_API = API_Model_Class(
    func_path=api_path + "/uprocess/set_syringe_flowrate",
    param=Py_SetSyringeFlowrate_Param,
    call_type="POST",
)


# set_process_flowrate function
class Py_SetProcessFlowrate_Param(BaseModel):
    """Function to set flowrate of the uProcess pump used in MoveFluid.

    Fields:
        flowrate_in[Union[int, float]]: 50-2800 ul/min
        flowrate_out[Union[int, float]]: 50-2800 ul/min
    """

    flowrate_in: Union[int, float]
    flowrate_out: Union[int, float]


Func_SetProcessFlowrate_API = API_Model_Class(
    func_path=api_path + "/uprocess/set_process_flowrate",
    param=Py_SetProcessFlowrate_Param,
    call_type="POST",
)


class Py_uSyringe_Status(BaseModel):
    syringe_alias: str
    enabled: bool = None
    connected_valve: str = None
    current_volume: Union[int, float] = None
    intake_flowrate: Union[int, float] = None
    outtake_flowrate: Union[int, float] = None


class Py_Valve_Status(BaseModel):
    valve_alias: str
    online: bool
    type: Literal["AV201", "AV801"]
    position: Literal["A", "B", "C", 1, 2, 3, 4, 5, 6, 7, 8, "None"]
    position_alias: Optional[str] = None


class Py_uManifold_Status(BaseModel):
    manifold_alias: str
    enabled: bool
    P1: Py_Valve_Status = None
    P2: Py_Valve_Status = None
    P3: Py_Valve_Status = None
    P4: Py_Valve_Status = None


class Py_uProcess_Status(BaseModel):
    uManifold: Optional[Dict[str, Py_uManifold_Status]] = None
    uSyringe: Optional[Dict[str, Py_uSyringe_Status]] = None


Func_uProcess_Status_API = API_Model_Class(
    func_path=api_path + "/uprocess/status", param=Py_uProcess_Status, call_type="GET"
)


uProcess_Register = Func_RegisterDevices_API
uProcess_Status = Func_uProcess_Status_API

uProcess_API_Dict = {
    "MOVE_FLUID": Func_MoveFluid_API,
    "SET_VALVES": Func_SetValves_API,
    "SET_VOLUME": Func_SetVolume_API,
    "SET_SYRINGE_FLOWRATE": Func_SetSyringeFlowrate_API,
    "SET_PROCESS_FLOWRATE": Func_SetProcessFlowrate_API,
}
