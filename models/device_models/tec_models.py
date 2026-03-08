from pydantic import BaseModel
from typing import Literal, Optional, Union, TypeVar, Generic, Mapping, Any, Dict
from models.device_models.uprocess_models import Py_USBInterface


class Py_Tec(BaseModel):
    usb_interface: Py_USBInterface
    channel: Literal[1, 2]
    max_temp: Union[int, float]
    sampling_period: Union[int, float]
    ramp_rate: Union[int, float]


def parse_tec_devices(config: Dict[str, Any]) -> Mapping[str, Py_Tec]:
    device: Dict[str, Any] = config["device"]
    tec_obj: Py_Tec = {}

    if "tec" in device.keys():
        for key in device["tec"]:
            # print((device["tec"][key]))
            tec_obj[key] = Py_Tec(**(device["tec"][key]))

    return tec_obj
