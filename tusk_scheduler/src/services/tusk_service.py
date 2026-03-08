from typing import Mapping, List, Dict, Union
from fastapi import UploadFile
import asyncio
from loguru import logger

# for testing
import os, sys

sys.path.insert(0, os.getcwd())

from models.top_config_models import Py_Field_ModuleSystem
from models.api_models.api_macro_helpers import API_Macro_Helper_Validated_Instance
from models.api_models.api_model_class import (
    API_Model_Validated_Instance,
    API_Model_Class,
)
from models.api_models.api_model_top import top_Register_Dict, top_Status_Dict
from models.device_models.device_models_top import Py_Device

from tusk_scheduler.src.services.config_service import ConfigManager
from tusk_scheduler.src.services.session_service import SessionManager


class ConfigTypeError(Exception): ...


class UnrecognizedServiceError(Exception): ...


class UnrecognizedServiceStatusError(Exception): ...


class TuskManager:

    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(TuskManager, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:
        """The TuskManager class follows the singleton pattern; instantiating the class will return a reference
        to the same class instance.

        The TuskManager class is responsible for the following:
            -Combining functionality of ConfigManager, SessionManager, and ScheduleManager.

        """
        if not hasattr(self, "initialized"):
            self._system_config_file_name: str

            self.cm = ConfigManager()
            self.sm = SessionManager()
            pass

        self.initialized = True

    def _get_system_config_module_field(
        self, file_name: str
    ) -> Mapping[int, Py_Field_ModuleSystem]:
        config_obj = self.cm.get_config_obj(file_name=file_name)
        if config_obj.get_config_type() == "System":
            return config_obj.get_module()
        else:
            raise ConfigTypeError(
                f"{file_name} is not a System Config type and cannot be loaded as the System Config."
            )

    def _get_module_config_device_field(self, file_name: str) -> Py_Device:
        config_obj = self.cm.get_config_obj(file_name=file_name)
        if config_obj.get_config_type() == "Module":
            return config_obj.get_device()
        else:
            raise ConfigTypeError(
                f"{file_name} is not a Module Config type and cannot be loaded as of the Module Configs."
            )

    def _get_module_config_macros(self, file_name: str) -> Dict[
        str,
        List[Union[API_Model_Validated_Instance, API_Macro_Helper_Validated_Instance]],
    ]:
        config_obj = self.cm.get_config_obj(file_name=file_name)
        if config_obj.get_config_type() == "Module":
            return config_obj.get_macros()
        else:
            raise ConfigTypeError(
                f"{file_name} is not a Module Config type and does not contain a valid module macros section."
            )

    def _get_module_config_macro_descriptions(self, file_name: str) -> Dict[str, str]:
        config_obj = self.cm.get_config_obj(file_name=file_name)
        if config_obj.get_config_type() == "Module":
            return config_obj.get_macro_descriptions()
        else:
            raise ConfigTypeError(
                f"{file_name} is not a Module Config type and does not contain a valid module macros section."
            )

    def _get_all_module_config_macro_descriptions(
        self, system_modules: Mapping[int, Py_Field_ModuleSystem]
    ) -> Dict[int, Dict[str, str]]:
        macro_descriptions = {}
        for module_num in system_modules.keys():
            module: Py_Field_ModuleSystem = system_modules[module_num]
            macro_descriptions[module_num] = self._get_module_config_macro_descriptions(
                file_name=module.module_config_file
            )

        return macro_descriptions

    async def load_system_config(self, file_name: str, localhost: bool = False):
        """Must be wrapped in Try/Except!

        Args:
            file_name (str): _description_
            localhost (bool, optional): _description_. Defaults to False.

        Raises:
            FileNotFoundError: _description_
        """
        # Check if system_config is cached in ConfigManager. If succesful, store module reference in system_modules var.
        system_modules = None
        if file_name in self.cm.list_cached():
            system_modules = self._get_system_config_module_field(file_name=file_name)
            macro_descs = self._get_all_module_config_macro_descriptions(
                system_modules=system_modules
            )
        elif file_name in self.cm.list_saved():
            await self.cm.load_saved(file_name=file_name)
            system_modules = self._get_system_config_module_field(file_name=file_name)
            macro_descs = self._get_all_module_config_macro_descriptions(
                system_modules=system_modules
            )
        else:
            raise FileNotFoundError(
                f"File: {file_name} not found, please add to ConfigManager before loading."
            )

        self._system_config_file_name = file_name

        # Spawn nodes if localhost = true
        if localhost:
            pass

        # Add system_modules to SessionManager
        await self.sm.async_init(
            system_modules=system_modules, module_macro_desc=macro_descs
        )

    async def get_system_config_file_name(self) -> str:
        return self._system_config_file_name

    async def load_module_macros(self):
        for module_id in self.sm.get_session_ids():
            file_name = self.sm.get_session(module_id).get_module_config_file()
            module_macros: Dict[
                str,
                List[
                    Union[
                        API_Model_Validated_Instance,
                        API_Macro_Helper_Validated_Instance,
                    ]
                ],
            ]
            if file_name in self.cm.list_cached():
                module_macros = self._get_module_config_macros(file_name)
            elif file_name in self.cm.list_saved():
                await self.cm.load_saved(file_name=file_name)
                module_macros = self._get_module_config_macros(file_name)
            else:
                raise FileNotFoundError(
                    f"File: {file_name} not found, please add to ConfigManager before loading module macros."
                )

            self.sm.store_converted_macro_dict(
                module_id=module_id, converted_macro_dict=module_macros
            )

    async def register_module_devices(
        self,
        register_dict: Dict[str, API_Model_Class],
        status_dict: Dict[str, API_Model_Class],
    ):
        for module_id in self.sm.get_session_ids():
            file_name = self.sm.get_session(module_id).get_module_config_file()
            devices = self._get_module_config_device_field(file_name=file_name)

            for service_name in devices.model_dump(exclude_none=True).keys():
                if service_name in register_dict.keys():
                    coro_model = register_dict[service_name]
                    data = devices.model_dump_json(exclude_none=True)
                    # # print(data)
                    try:
                        await self.sm.get_session(
                            module_id=module_id
                        ).a_register_device(
                            service_name=service_name, model=coro_model, data=data
                        )
                    except Exception as err:
                        logger.error(f"Error registering device: {service_name}")
                        logger.exception(err)
                else:
                    raise UnrecognizedServiceError(
                        f"'{service_name}' is not a recognized service."
                    )

                if service_name in top_Status_Dict.keys():
                    await self.sm.get_session(
                        module_id=module_id
                    ).schedule_device_status_task(
                        device_key=service_name, api_model=status_dict[service_name]
                    )
                else:
                    raise UnrecognizedServiceStatusError(
                        f"'{service_name}' does not have a status api call."
                    )


if __name__ == "__main__":

    async def main():
        tm = TuskManager()

        tm.cm.delete_saved()

        with open("./config_master/module_config_ex2.toml", "rb") as f:
            f_module_config = UploadFile(file=f, filename="module_config_ex2.toml")

            await tm.cm.add(f=f_module_config, type="Module")

        with open("./config_master/system_config_ex.toml", "rb") as f:
            f_system_config = UploadFile(file=f, filename="system_config_ex.toml")

            await tm.cm.add(f=f_system_config, type="System")

        await tm.load_system_config(file_name="system_config_ex.toml", localhost=True)
        logger.success("Loaded system config!")
        print(tm.sm._sessions)

        await tm.load_module_macros()

        await tm.register_module_devices(register_dict=top_Register_Dict)

        await tm.sm.get_session(1).run_macro("M0")
        await tm.sm.get_session(2).run_macro("M1")

    asyncio.run(main())
