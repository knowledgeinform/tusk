from pydantic import BaseModel
from typing import Literal, Optional, Union, TypeVar, Generic, Mapping, Any, Dict
from models.device_models.uprocess_models import Py_USBInterface


class Py_MotorController(BaseModel):
    usb_interface: Py_USBInterface
    default_speed: int
    open_position: Optional[int]
    closed_position: Optional[int]


def parse_mc_devices(config: Dict[str, Any]) -> Dict[str, Py_MotorController]:
    device: Dict[str, Any] = config["device"]
    mc_obj: Dict[str, Py_MotorController] = {}

    if "motorcontroller" in device.keys():
        for key in device["motorcontroller"]:
            # print((device["tec"][key]))
            mc_obj[key] = Py_MotorController(**(device["motorcontroller"][key]))

    return mc_obj
