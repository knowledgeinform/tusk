# native python packages
from typing import Literal, Union, Dict, Mapping, Any, Type, List
import json
import os
import shutil
import tomllib
from _collections_abc import Coroutine
import array


# fastapi packages
from pydantic import ValidationError, BaseModel
from fastapi import UploadFile


# custom modules
from models.top_config_models import (
    Py_Top_ModuleConfig,
    Py_Top_SystemConfig,
    Py_Field_Configuration,
    Py_Field_ModuleSystem,
    Py_Macro_Top,
    Py_Macro_LineBase,
)
from models.api_models.api_model_class import (
    API_Model_Class,
    API_Model_Validated_Instance,
)
from models.api_models.api_macro_helpers import (
    macroHelper_API_Dict,
    API_Macro_Class,
    Py_MacroCall,
    Py_MacroLoop,
    Py_MacroSleep,
    API_Macro_Helper_Validated_Instance,
)
from models.api_models.api_model_top import top_API_Dict
from models.device_models.device_models_top import Py_Device

from tusk_scheduler.src.services.scheduler_macro_service import MacroUpdateFactory

# ~~~~~~~~~~~~ Config Handling Exceptions ~~~~~~~~~~~~~~~~~~~


class FileFormatError(Exception): ...


class TOMLParsingError(Exception):

    def __init__(self, file_name: str, parsing_error) -> None:
        """Exception raised when validation of module config dict fails.

        Args:
            file_name (str): name of parsed module file.
            parsing_error (Exception): parsing error exception caught from attempting to parse toml file.
        """
        message = f"File '{file_name}' does not match TOML standard. Parsing errors:\n{parsing_error}"
        super().__init__(message)


class UnknownMacroLineFunction(Exception):

    def __init__(self, macro_func_str: str, macro_num: str, line_num: str) -> None:

        message = f"Macro {macro_num}:{line_num} includes function '{macro_func_str}' which is not a known macro helper/api function."
        super().__init__(message)


class InvalidMacroLineFunction(Exception):

    def __init__(
        self, macro_func_str: str, macro_num: str, line_num: str, validation_error
    ) -> None:

        message = f"Macro {macro_num}:{line_num} includes function '{macro_func_str}' which is invalidly formatted. Validation errors:\n{validation_error}."
        super().__init__(message)


class MacroConfigValidationError(Exception):
    def __init__(self, file_name, err_list) -> None:
        message = (
            f"File '{file_name}' does not use valid MACRO functions. See error list:\n"
        )
        for err in err_list:
            message = message + "\t" + str(err) + "\n"
        super().__init__(message)


class ModuleConfigValidationError(Exception):

    def __init__(self, file_name, validation_error) -> None:
        """Exception raised when validation of module config dict fails.

        Args:
            file_name (_type_): name of parsed module file.
            validation_error (_type_): ValidationError exception caught from attempting to validate parsed config_dict.
        """
        message = f"File '{file_name}' does not macth the Module Config template. Validation errors:\n{validation_error}"
        super().__init__(message)


class SystemConfigValidationError(Exception):

    def __init__(self, file_name, validation_error) -> None:
        """Exception raised when validation of system config dict fails.

        Args:
            file_name (_type_): name of parsed system file.
            validation_error (_type_): ValidationError exception caught from attempting to validate parsed config_dict.
        """
        message = f"File '{file_name}' does not macth the System Config template. Validation errors:\n{validation_error}"
        super().__init__(message)


# ~~~~~~~~~~~~~~~~~~~ ConfigObj Validation Classes ~~~~~~~~~~~~~~~~~~~~~
class BaseMacroObj:
    def __init__(
        self,
        file_name: str,
        macro_model: Py_Macro_Top,
        api_dict: Dict[str, API_Model_Class],
        macro_helper_dict: Dict[str, API_Macro_Class],
    ) -> None:
        self._file_name = file_name
        self._macro_model_dict = macro_model.model_dump()
        self._api_dict = api_dict
        self._macro_helper_dict = macro_helper_dict
        self._parse_macro_dict: Dict[
            str,
            List[
                Union[API_Model_Validated_Instance, API_Macro_Helper_Validated_Instance]
            ],
        ] = {}  #
        self._converted_macro_dict: Dict[
            str,
            List[
                Union[API_Model_Validated_Instance, API_Macro_Helper_Validated_Instance]
            ],
        ] = {}
        self._macro_descriptions: Dict[str, str] = {}

        self._parse_macro()

        for macro_num in self._parse_macro_dict.keys():
            self._recursive_convert_macro_dict(macro_num=macro_num)

    def __repr__(self) -> str:
        return self._display_converted_macro_list()

    def _validate_line(self, macro_line: Dict, macro_num: str, line_num: str):
        func_str = macro_line["func"]
        if func_str in macroHelper_API_Dict.keys():
            try:
                v_param = macroHelper_API_Dict[func_str].param(**macro_line)
            except Exception as err:
                raise InvalidMacroLineFunction(
                    macro_func_str=func_str,
                    validation_error=err,
                    macro_num=macro_num,
                    line_num=line_num,
                )

            return API_Macro_Helper_Validated_Instance(
                param=v_param,
                procedural=macroHelper_API_Dict[func_str].procedural,
                func_path=macroHelper_API_Dict[func_str].func_path,
            )

        elif func_str in top_API_Dict.keys():
            try:
                v_param: Type[BaseModel] = top_API_Dict[func_str].param(**macro_line)
            except Exception as err:
                raise InvalidMacroLineFunction(
                    macro_func_str=func_str,
                    validation_error=err,
                    macro_num=macro_num,
                    line_num=line_num,
                )

            return API_Model_Validated_Instance(
                data_json=v_param.model_dump_json(),
                call_type=top_API_Dict[func_str].call_type,
                func_path=top_API_Dict[func_str].func_path,
            )
        else:
            raise UnknownMacroLineFunction(
                macro_func_str=func_str, macro_num=macro_num, line_num=line_num
            )

    def _parse_macro(self):
        err_list = []
        for macro_num in self._macro_model_dict.keys():
            macro: Dict = self._macro_model_dict[macro_num]
            line_list = []
            validated_line: Union[
                API_Macro_Helper_Validated_Instance, API_Model_Validated_Instance
            ]
            for line_num in macro.keys():
                if line_num == "description":
                    self._macro_descriptions[macro_num] = macro["description"]
                else:
                    line: Dict = macro[line_num]
                    try:
                        validated_line = self._validate_line(
                            macro_line=line, macro_num=macro_num, line_num=line_num
                        )
                        line_list.append(validated_line)
                    except Exception as err:
                        err_list.append(err)
            self._parse_macro_dict[macro_num] = line_list

        if len(err_list) > 0:
            raise MacroConfigValidationError(
                file_name=self._file_name, err_list=err_list
            )

    def _recursive_convert_macro_dict(self, macro_num) -> None:

        macro: List[
            Union[API_Model_Validated_Instance, API_Macro_Helper_Validated_Instance]
        ] = self._parse_macro_dict[macro_num]

        if macro_num in self._converted_macro_dict.keys():
            return None
        else:
            self._converted_macro_dict[macro_num] = []

            # Append MacroUpdate for MACRO START
            self._converted_macro_dict[macro_num].append(
                MacroUpdateFactory.update_start(macro_num=macro_num)
            )

        for i in range(len(macro)):
            line = macro[i]

            if isinstance(line, API_Macro_Helper_Validated_Instance):
                # Using type() instead of isinstance() to only check against subclass, not parent class!
                if type(line.param) == Py_MacroCall:

                    # Append MacroUpdate for MACRO_CALL
                    self._converted_macro_dict[macro_num].append(
                        MacroUpdateFactory.update_macro_call(
                            macro_num=line.param.macro_num, param=line.param
                        )
                    )

                    self._recursive_convert_macro_dict(line.param.macro_num)
                    recur_macro_list: List[
                        Union[
                            API_Model_Validated_Instance,
                            API_Macro_Helper_Validated_Instance,
                        ]
                    ] = self._converted_macro_dict[line.param.macro_num]
                    for item in recur_macro_list:
                        self._converted_macro_dict[macro_num].append(item)

                    self._converted_macro_dict[macro_num].append(
                        MacroUpdateFactory.update_reset_iteration(
                            macro_num=line.param.macro_num
                        )
                    )

                elif type(line.param) == Py_MacroLoop:

                    self._recursive_convert_macro_dict(line.param.macro_num)
                    recur_macro_list: List[
                        Union[
                            API_Model_Validated_Instance,
                            API_Macro_Helper_Validated_Instance,
                        ]
                    ] = self._converted_macro_dict[line.param.macro_num]
                    for i in range(line.param.count):

                        # Append MacroUpdate for MACRO_LOOP and update iteration count before each loop
                        self._converted_macro_dict[macro_num].append(
                            MacroUpdateFactory.update_macro_loop(
                                macro_num=line.param.macro_num,
                                iteration=i + 1,
                                total_iterations=line.param.count,
                                param=line.param,
                            )
                        )

                        for item in recur_macro_list:
                            self._converted_macro_dict[macro_num].append(item)

                    self._converted_macro_dict[macro_num].append(
                        MacroUpdateFactory.update_reset_iteration(
                            macro_num=line.param.macro_num
                        )
                    )

                else:

                    # Append MacroUpdate before each MACRO FUNC for macro helper functions (MACRO_SLEEP, MACRO_LOG)
                    self._converted_macro_dict[macro_num].append(
                        MacroUpdateFactory.update_func(
                            macro_num=macro_num,
                            macro_func=line.func_path,
                            param=line.param.model_dump(),
                        )
                    )

                    self._converted_macro_dict[macro_num].append(line)

            else:

                # Append MacroUpdate before each MACRO FUNC for macro api functions (e.g. UPROCESS_MOVE_FLUID)
                self._converted_macro_dict[macro_num].append(
                    MacroUpdateFactory.update_func(
                        macro_num=macro_num,
                        macro_func=line.func_path,
                        param=json.loads(line.data_json),
                    )
                )

                self._converted_macro_dict[macro_num].append(line)

        # Append MacroUpdate for MACRO STOP
        self._converted_macro_dict[macro_num].append(
            MacroUpdateFactory.update_stop(macro_num=macro_num)
        )

        return None

    def _display_converted_macro_list(self):
        msg = f"Converted Macro Dict:\n"
        for macro_num in self._converted_macro_dict.keys():
            msg = msg + f"Macro {macro_num}:\n"
            macro = self._converted_macro_dict[macro_num]
            for line in macro:
                msg = msg + f"\t{line}\n"

        return msg

    def get_macros(self):
        return self._converted_macro_dict

    def get_macro_descriptions(self):
        return self._macro_descriptions


class BaseConfigObj:
    def __init__(
        self, model: Py_Field_Configuration, config_type: Literal["Module", "System"]
    ):
        """Base config object with methods to access generic attributes from either the module or system configuration field.

        Args:
            model (Py_Field_Configuration): validated configuration field
            config_type (Literal[&quot;Module&quot;, &quot;System&quot;]): "Module" or "System" config
        """
        self._config_name = model.config_name
        self._description = model.description
        self._config_type = config_type

    def get_config_name(self) -> str:
        return self._config_name

    def get_description(self) -> str:
        return self._description

    def get_config_type(self) -> Literal["Module", "System"]:
        return self._config_type


class ModuleConfigObj(BaseConfigObj, BaseMacroObj):
    def __init__(self, config_dict: Mapping[str, Any], file_name: str):
        """ConfigObj used to access and manage attributes of validate module configs. **Should be wrapped in a try/except.

        Args:
            config_dict (Mapping[str, Any]): python dictionary of parsed toml file
            file_name (str): name of config file e.g. "module_config.toml"

        Raises:
            ModuleConfigValidationError: Exception raised when validation of module config dict fails.
        """

        # Validate config_dict with pydantic model:
        try:
            self._val = Py_Top_ModuleConfig(**config_dict)

        except ValidationError as err:
            raise ModuleConfigValidationError(file_name=file_name, validation_error=err)

        # Run init method of BaseConfigObj
        BaseConfigObj.__init__(
            self, model=self._val.configuration, config_type="Module"
        )

        BaseMacroObj.__init__(
            self,
            file_name=file_name,
            macro_model=self._val.macros,
            api_dict=top_API_Dict,
            macro_helper_dict=macroHelper_API_Dict,
        )

    def get_module_id(self) -> str:
        return self._val.module.module_id

    def get_val(self) -> Py_Top_ModuleConfig:
        return self._val

    def get_device(self) -> Py_Device:
        return self._val.device

    def get_device_dict(self) -> Dict:
        val_dict = self._val.model_dump()
        device = val_dict["device"]
        return device

    def get_device_json(self) -> str:
        device_dict = self.get_device_dict()
        return json.dumps(obj=device_dict, indent=4)


class SystemConfigObj(BaseConfigObj):

    def __init__(self, config_dict: Mapping[str, Any], file_name: str):
        """ConfigObj used to access and manage attributes of validate system configs. **Should be wrapped in a try/except.

        Args:
            config_dict (Mapping[str, Any]): python dictionary of parsed toml file
            file_name (str): name of config file e.g. "system_config.toml"

        Raises:
            SystemConfigValidationError: Exception raised when validation of module config dict fails.
        """

        # Validate config_dict with pydantic model:
        try:
            self._val = Py_Top_SystemConfig(**config_dict)

        except ValidationError as err:
            raise SystemConfigValidationError(file_name=file_name, validation_error=err)

        super().__init__(model=self._val.configuration, config_type="System")

    def get_system_name(self) -> str:
        return self._val.system.name

    def get_val(self) -> Py_Top_SystemConfig:
        return self._val

    def get_module(self) -> Mapping[int, Py_Field_ModuleSystem]:
        return self._val.module


# ~~~~~~~~~~~~~~~~~~~~~ ConfigManager ~~~~~~~~~~~~~~~~~~~~~~
class ConfigManager:

    configs_path = "./tusk_scheduler/src/configs/"

    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(ConfigManager, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:
        """The ConfigManager class follows the singleton pattern; instantiating the class will return a reference
        to the same class instance.

        The ConfigManager class is responsible for the following:
            -Parse, validate, and save uploaded config files\n
            -List cached and saved configs\n
            -Allow user to download, update, or delete stored configs\n

        """
        if not hasattr(self, "initialized"):
            self._cached_configs: Dict[str, Union[ModuleConfigObj, SystemConfigObj]] = (
                {}
            )

        self.initialized = True

    def _save_config_UploadFile(self, f: UploadFile) -> None:
        """Saves local copy of UploadFile in the configs directory of the TuskScheduler.

        Args:
            f (UploadFile): file uploaded by user through config_api.py endpoint.
        """
        config_file_path = self.configs_path + f.filename

        with open(config_file_path, "xb") as buffer:
            shutil.copyfileobj(f.file, buffer)

    async def _parse_config_UploadFile(
        self, f: UploadFile, save: bool
    ) -> Dict[str, Any]:
        """Async method - must be awaited. Parses the upload file into a python dict
        and saves if valid TOML file.

        Args:
            f (UploadFile): file uploaded by user through config_api.py endpoint.

        Raises:
            FileFormatError: f is not a .toml file
            TOMLParsingError: f does not meet the TOML format standard

        Returns:
            Mapping[str, Any]: python dict of parsed f.
        """
        if not (f.filename.endswith(".toml")):
            raise FileFormatError(
                f"Uploaded config '{f.filename}' must be a .toml format."
            )
        else:
            try:
                toml_string = (await f.read()).decode()
                # print(toml_string)
                temp_config_dict = tomllib.loads(toml_string)
                # print(temp_config_dict)

                # if succesful, save in config directory
                if save:
                    await f.seek(
                        0
                    )  # resets file_pointer to beginning of file to allow saving.
                    self._save_config_UploadFile(f)

                return temp_config_dict

            except Exception as err:
                raise TOMLParsingError(file_name=f.filename, parsing_error=err)

    def _validate_config_dict(
        self,
        file_name: str,
        config_dict: Mapping[str, Any],
        type: Literal["Module", "System"],
    ) -> Union[ModuleConfigObj, SystemConfigObj]:
        """Validate passed module or system config dict. Used after config file is parsed into a config dict.

        Args:
            file_name (str): _description_
            config_dict (Mapping[str, Any]): _description_
            type (Literal[&quot;Module&quot;, &quot;System&quot;]): _description_

        Raises:
            TypeError: raised when provided type argument is not "Module" or "System"
            ValidationError: raised by failed validation through pydantic model.

        Returns:
            Union[Py_Top_ModuleConfig, Py_Top_SystemConfig]: _description_
        """

        if type == "Module":
            validated_config = ModuleConfigObj(
                config_dict=config_dict, file_name=file_name
            )
            return validated_config
        elif type == "System":
            validated_config = SystemConfigObj(
                config_dict=config_dict, file_name=file_name
            )
            return validated_config
        else:
            raise TypeError(
                f"Type must be Literal['Module','System']; '{type}' is not a valid config type."
            )

    def _add_cached_config(
        self, file_name: str, config: Union[Py_Top_ModuleConfig, Py_Top_SystemConfig]
    ):
        self._cached_configs[file_name] = config

    async def add(
        self, f: UploadFile, type: Literal["Module", "System"], save: bool = True
    ):

        # parse upload file into valid python dict
        configDict = await self._parse_config_UploadFile(f=f, save=save)

        # validate dict as module or system config and cache
        try:
            validated_config = self._validate_config_dict(
                file_name=f.filename, config_dict=configDict, type=type
            )
        except Exception as err:
            self.remove(file_name=f.filename)
            raise err

        self._add_cached_config(f.filename, validated_config)

    def list_cached(self):
        return self._cached_configs.keys()

    def clear_cached(self):
        self._cached_configs.clear()

    def remove(self, file_name: str):
        if file_name in self.list_cached():
            self._cached_configs.pop(file_name)

        if file_name in os.listdir(self.configs_path):
            file_path = self.configs_path + file_name
            os.remove(file_path)
        else:
            raise OSError(
                f"File '{file_name}' does not exist in the saved configs directory."
            )

    def delete_saved(self):
        for file_name in os.listdir(self.configs_path):
            file_path = self.configs_path + file_name
            # print(f"Deleting: {file_path}")
            os.remove(file_path)

    def list_saved(self) -> List[str]:
        return os.listdir(self.configs_path)

    async def load_saved(self, file_name: str):
        if file_name in os.listdir(self.configs_path):
            file_path = self.configs_path + file_name

            with open(file_path, "rb") as f:
                temp = UploadFile(file=f, filename=file_name)

                config_dict: Dict = await self._parse_config_UploadFile(
                    f=temp, save=False
                )

                validated_config: Union[Py_Top_ModuleConfig, Py_Top_SystemConfig]

                if "system" in config_dict.keys():
                    validated_config = self._validate_config_dict(
                        file_name=file_name, config_dict=config_dict, type="System"
                    )
                else:
                    validated_config = self._validate_config_dict(
                        file_name=file_name, config_dict=config_dict, type="Module"
                    )
                self._add_cached_config(file_name, validated_config)
        else:
            raise FileNotFoundError(
                f"File: {file_name} not found, please add to ConfigManager before loading."
            )

    async def load_all_saved(self):
        files = self.list_saved()
        for file in files:
            await self.load_saved(file_name=file)

    def get_config_obj(self, file_name: str) -> Union[ModuleConfigObj, SystemConfigObj]:
        return self._cached_configs.get(file_name)
