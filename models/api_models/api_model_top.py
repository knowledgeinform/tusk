from models.api_models.sample_processing_api_models import (
    uProcess_API_Dict,
    uProcess_Register,
    uProcess_Status,
)
from models.api_models.tec_api_models import TEC_API_Dict, TEC_Register, TEC_Status

from models.api_models.motor_controller_api_models import (
    MotorController_API_Dict,
    MotorController_Register,
    MotorController_Status,
)


top_API_Dict = {}

top_API_Dict.update(uProcess_API_Dict)
top_API_Dict.update(TEC_API_Dict)
top_API_Dict.update(MotorController_API_Dict)


# Key must be the same as the table header in the config file. I.e. "uprocess" or "tec."
top_Register_Dict = {
    "uprocess": uProcess_Register,
    "tec": TEC_Register,
    "motorcontroller": MotorController_Register,
}

top_Status_Dict = {
    "uprocess": uProcess_Status,
    "tec": TEC_Status,
    "motorcontroller": MotorController_Status,
}
