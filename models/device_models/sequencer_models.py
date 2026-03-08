from pydantic import BaseModel, Field
from typing import Literal, Optional, Union, TypeVar, Generic, Mapping, Any, Dict


class Py_Sequencer(BaseModel):
    project_name: str
    server_ip_addr: str
    server_ip_port: int
    host: str = "localhost"
    position: str
    default_duration: int
    base_call_output: str
    kit: str


def parse_sequencer_devices(config: Dict[str, Any]) -> Dict[str, Py_Sequencer]:
    device: Dict[str, Any] = config["device"]
    seq_obj: Dict[str, Py_Sequencer] = {}

    if "sequencer" in device.keys():
        for key in device["sequencer"]:
            # print((device["tec"][key]))
            seq_obj[key] = Py_Sequencer(**(device["sequencer"][key]))

    return seq_obj
