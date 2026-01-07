import pytest
import pytest_asyncio
from typing import Dict, Mapping
import tomllib

from fastapi import UploadFile

# #Adding project root to path
import os, sys

print(os.getcwd())
sys.path.insert(0, os.getcwd())
print(sys.path)

from tusk_scheduler.src.services import config_service as CS
from models.top_config_models import (
    Py_Field_ModuleBase,
    Py_Field_Configuration,
    Py_Macro_Top,
)
from models.api_models.api_macro_helpers import macroHelper_API_Dict
from models.api_models.sample_processing_api_models import uProcess_API_Dict


@pytest.fixture
def fix_fail_BasicDict() -> Dict:
    """Basic fail dict to model invalid config_dict.

    Returns:
        Dict: {"test":"failed"}
    """
    fail_dict = {"test": "failed"}
    return fail_dict


@pytest.fixture
def fix_pass_ModuleConfigDict() -> Dict:
    module_field = Py_Field_ModuleBase(
        module_name="module_name_here", module_id=10, ip_addr="127.0.0.1", ip_port=9000
    ).model_dump()

    configuration_field = Py_Field_Configuration(
        config_name="test_coonfig",
        version="1.0.1",
        date="9/23/2023",
        author="Stav",
        description="Hello World!",
    ).model_dump()

    device_field = {"device": {"d1": 10}}

    macros_field = {
        "macros": {
            "M0": {
                "L0": {"func": "MACRO_LOG", "msg": "Hi"},
            }
        }
    }

    pass_dict = {
        "module": module_field,
        "configuration": configuration_field,
        **device_field,
        **macros_field,
    }
    return pass_dict


@pytest.fixture
def fix_ReadMasterModuleConfig() -> Dict:
    with open("./config_master/module_config_ex.toml", "rb") as f:
        config_dict = tomllib.load(f)

    return config_dict


@pytest.fixture
def fix_ExampleMacroValidation() -> Dict:
    macro_test = {
        "M0": {"L0": {"func": "hello"}, "L1": {"func": "bye"}},
        "M1": {"L0": {"func": "hello"}, "L1": {"func": "bye"}},
    }

    macro_validated = Py_Macro_Top(**macro_test)

    return macro_validated


@pytest.fixture
def fix_pass_ExampleMacroValidation() -> Dict:
    macro_test = {
        "M0": {
            "L0": {"func": "SET_VOLUME", "syrSelect": "S1", "targetVol": 100},
            "L1": {"func": "SET_VOLUME", "syrSelect": "S1", "targetVol": 100},
            "L2": {"func": "MACRO_CALL", "macro_num": "M1"},
            "L3": {"func": "MACRO_LOOP", "macro_num": "M2", "count": 3},
        },
        "M1": {
            "L0": {"func": "SET_VOLUME", "syrSelect": "S1", "targetVol": 100},
            "L1": {"func": "SET_VOLUME", "syrSelect": "S1", "targetVol": 100},
            "L2": {"func": "MACRO_LOOP", "macro_num": "M2", "count": 3},
        },
        "M2": {"L0": {"func": "MACRO_LOG", "msg": "Testing Testing 1 2 3!"}},
    }

    macro_validated = Py_Macro_Top(**macro_test)

    return macro_validated


def test_ModuleConfigObj_basicFailDict(fix_fail_BasicDict):
    """TEST: Checks ModuleConfigValidationError is raised on top-level invalid module config dict
    and invalid .toml filename is included in the exception.
    """
    with pytest.raises(CS.ModuleConfigValidationError) as err:
        CS.ModuleConfigObj(fix_fail_BasicDict, "fail.toml")

    print(err)
    assert "fail.toml" in str(err.value)


def test_ModuleConfigObj_passDict(fix_pass_ModuleConfigDict):
    mc = CS.ModuleConfigObj(fix_pass_ModuleConfigDict, "pass.toml")
    assert mc.get_macros().M0.L0.func == "MACRO_LOG"


def test_ModuleConfigObj_passMasterModuleConfig(fix_ReadMasterModuleConfig):
    mc = CS.ModuleConfigObj(fix_ReadMasterModuleConfig, "module_config_ex.toml")


def test_fail_BaseMacroObj_output(fix_ExampleMacroValidation):
    with pytest.raises(CS.MacroConfigValidationError) as err:
        bmo = CS.BaseMacroObj(
            macro_model=fix_ExampleMacroValidation,
            api_dict=uProcess_API_Dict,
            macro_helper_dict=macroHelper_API_Dict,
            file_name="test.toml",
        )

        print(bmo)


def test_BaseMacroObj_passMacroDict(fix_pass_ExampleMacroValidation):
    bmo = CS.BaseMacroObj(
        macro_model=fix_pass_ExampleMacroValidation,
        api_dict=uProcess_API_Dict,
        macro_helper_dict=macroHelper_API_Dict,
        file_name="test.toml",
    )

    print(bmo)


# ~~~~~~~~~~~ ConfigManager Tests ~~~~~~~~~~~~~


@pytest.mark.asyncio
async def test_ConfigManager_failFileFormatErrorUploadFile():
    CM = CS.ConfigManager()

    with open("./tusk_scheduler/tests/files/file_format_error.txt", "rb") as f:
        f_UploadFile = UploadFile(file=f, filename="file_format_error.txt")

        with pytest.raises(CS.FileFormatError) as err:
            await CM._parse_config_UploadFile(f=f_UploadFile, save=True)

    print(err)


@pytest.mark.asyncio
async def test_ConfigManager_failTOMLParsingErrorUploadFile():
    CM = CS.ConfigManager()
    with open("./tusk_scheduler/tests/files/toml_parsing_error.toml", "rb") as f:
        f_UploadFile = UploadFile(file=f, filename="toml_parsing_error.toml")

        with pytest.raises(CS.TOMLParsingError) as err:
            await CM._parse_config_UploadFile(f=f_UploadFile, save=True)

        print(err)


@pytest.mark.asyncio
async def test_ConfigManager_passParseConfigUploadFile():
    CM = CS.ConfigManager()
    with open("./config_master/module_config_ex.toml", "rb") as f:
        f_UploadFile = UploadFile(file=f, filename="module_config_ex.toml")

        parsed_dict = await CM._parse_config_UploadFile(f=f_UploadFile, save=True)
        print(f"Parsed dict: {parsed_dict}")

    assert os.path.exists("./tusk_scheduler/src/configs/module_config_ex.toml")


@pytest.mark.asyncio
async def test_ConfigManager_passSingleton():
    CM1 = CS.ConfigManager()
    CM2 = CS.ConfigManager()

    assert CM1 == CM2


@pytest.mark.asyncio
async def test_ConfigManager_SingletonSingleInit():
    CM1 = CS.ConfigManager()
    CM1._cached_configs["hello"] = "world"
    CM1 = CS.ConfigManager()

    assert "hello" in CM1.list_cached()


@pytest.mark.asyncio
async def test_ConfigManager_addModuleSystemConfigs():
    CM = CS.ConfigManager()
    with open("./config_master/module_config_ex.toml", "rb") as f:
        f_UploadFile = UploadFile(file=f, filename="module_config_ex.toml")

        await CM.add(f=f_UploadFile, type="Module")

    CM.get_config_obj("module_config_ex.toml").get_device()

    with open("./config_master/system_config_ex.toml", "rb") as f:
        f_UploadFile = UploadFile(file=f, filename="system_config_ex.toml")

        await CM.add(f=f_UploadFile, type="System")

    cached_configs = CM.list_cached()

    print(cached_configs)

    assert ("module_config_ex.toml" in cached_configs) and (
        "system_config_ex.toml" in cached_configs
    )


@pytest.mark.asyncio
async def test_ConfigManager_addTypeError():
    CM = CS.ConfigManager()
    with open("./config_master/module_config_ex.toml", "rb") as f:
        f_UploadFile = UploadFile(file=f, filename="module_config_ex.toml")

        with pytest.raises(TypeError) as err:
            await CM.add(f=f_UploadFile, type="hello")

        print(err)


@pytest.mark.asyncio
async def test_ConfigManager_removeError():
    CM = CS.ConfigManager()

    with pytest.raises(OSError) as err:
        CM.remove("hello.toml")

    print(err)


@pytest.mark.asyncio
async def test_ConfigManager_removeSuccess():
    CM = CS.ConfigManager()

    CM.remove("module_config_ex.toml")
    CM.remove("system_config_ex.toml")

    cached_configs = CM.list_cached()
    assert not ("module_config_ex.toml" in cached_configs) and not (
        "system_config_ex.toml" in cached_configs
    )


@pytest.mark.asyncio
async def test_ConfigManager_clearCached():
    CM = CS.ConfigManager()
    CM.clear_cached()
    print(f"Cache configs: {CM.list_cached()}")
    assert len(CM.list_cached()) == 0


@pytest.mark.asyncio
async def test_ConfigManager_loadConfig():
    CM = CS.ConfigManager()
    with open("./config_master/module_config_ex.toml", "rb") as f:
        f_UploadFile = UploadFile(file=f, filename="module_config_ex.toml")

        await CM.add(f=f_UploadFile, type="Module")

    with open("./config_master/system_config_ex.toml", "rb") as f:
        f_UploadFile = UploadFile(file=f, filename="system_config_ex.toml")

        await CM.add(f=f_UploadFile, type="System")

    CM.clear_cached()

    await CM.load_saved("module_config_ex.toml")
    await CM.load_saved("system_config_ex.toml")

    assert ("module_config_ex.toml" in CM.list_cached()) and (
        "system_config_ex.toml" in CM.list_cached()
    )
