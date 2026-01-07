from pydantic import BaseModel
from typing import Literal, Optional, Union, TypeVar, Generic, Mapping, Any, Dict, List
import tomllib


class Py_USBInterface(BaseModel):
    serial_number: str
    pnp_id: Optional[str] = None


class Py_ValveModel(BaseModel):
    alias: str
    type: Literal["AV201", "AV801"]
    ports: List[str]


class Py_ValveManifold(BaseModel):
    addr: int
    P1: Optional[Py_ValveModel] = None
    P2: Optional[Py_ValveModel] = None
    P3: Optional[Py_ValveModel] = None
    P4: Optional[Py_ValveModel] = None


class Py_SyringePump(BaseModel):
    addr: int
    volume_ul: int
    default_flowrate: Union[int, float]
    purge_fill_flowrate: Union[int, float]


class Py_Uprocess(BaseModel):
    usb_interface: Py_USBInterface
    valve_manifold: Mapping[str, Py_ValveManifold] = None
    syringe_pump: Mapping[str, Py_SyringePump] = None
    syringe_valve_connection: Mapping[str, str] = None


def parse_uprocess_devices(config: Dict[str, Any]) -> Py_Uprocess:
    device: Dict[str, Any] = config["device"]
    uprocess_obj: Py_Uprocess = {}
    if "uprocess" in device.keys():
        uprocess: Dict[str, Any] = device["uprocess"]

        if "usb_interface" in uprocess.keys():
            uprocess_obj["usb_interface"] = Py_USBInterface(
                **(uprocess["usb_interface"])
            )

            if "valve_manifold" in uprocess.keys():
                valve_manifold = {}
                for key in uprocess["valve_manifold"]:
                    valve_manifold[key] = Py_ValveManifold(
                        **(uprocess["valve_manifold"][key])
                    )
                uprocess_obj["valve_manifold"] = valve_manifold

            if "syringe_pump" in uprocess.keys():
                syringe_pump = {}
                for key in uprocess["syringe_pump"]:
                    syringe_pump[key] = Py_SyringePump(
                        **(uprocess["syringe_pump"][key])
                    )
                uprocess_obj["syringe_pump"] = syringe_pump

            if "syringe_valve_connection" in uprocess.keys():
                uprocess_obj["syringe_valve_connection"] = uprocess[
                    "syringe_valve_connection"
                ]

            uprocess_obj = Py_Uprocess(**uprocess_obj)
        else:
            raise ValueError(
                f'Configuration file uprocess device: {config["configuration"]} is missing the usb_interface field'
            )

    return uprocess_obj
