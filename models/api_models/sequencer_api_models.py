from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from datetime import date

from models.device_models.device_models_top import Py_Device
from models.api_models.api_model_class import API_Model_Class


class Py_BaseCallProcess(BaseModel):
    code: Optional[int]
    logs: List[str]
    outputfile: Optional[str]


class Py_Basecalling(BaseModel):
    basecallpid: Optional[int]
    basecallprocess: Py_BaseCallProcess
    compresspid: Optional[int]


class Py_SequencingDescription(BaseModel):
    error_info: Optional[str] = None
    name: str
    parent_name: str
    protocol_state: str
    rpc_port: Optional[Dict] = None
    secure: str
    secure_grpc_web: str
    state: str


class Py_RunInfo(BaseModel):
    date: date
    deviceid: str
    flow_cell_id: str
    identifier: str
    output_path: str
    protocol_id: str
    runid: str
    state: str


class Py_Positions(BaseModel):
    description: Optional[Py_SequencingDescription]
    name: str
    run_infos: List[Py_RunInfo]
    state: str


class Py_Sequencing(BaseModel):
    message: str
    positions: List[Py_Positions]


class Py_Sequencer_Status_Call(BaseModel):
    basecalling: Py_Basecalling
    sequencing: Py_Sequencing


# ------------------------------- Tusk API Models -------------------------------------

api_path = "/api"


class Py_Minion_Status(BaseModel):
    busy: bool
    run_info: Py_RunInfo


class Py_Sequencer_Status(BaseModel):
    minion: Py_Minion_Status


Func_Sequencer_Status_API = API_Model_Class(
    func_path=api_path + "/sequencer/status",
    param=Py_Sequencer_Status,
    call_type="GET",
)
