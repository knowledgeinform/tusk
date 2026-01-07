# Tusk Scheduler Documentation

## Notes
1. Samples loaded --> send query to systemd to trigger sequencer w/ params
   1. Output directory (str) - config param (optional)
   2. Sample kits  (30-40 options, str) - one and done config param
   3. Basecall configuration (20 options, str) - one and done config param 
   4. Barcoding (30-40 options, str) - dynamic change --> macro call param (optional)
      1. **heavy testing, disabled for now 
2. Interface 
   1. Start --> send all params **unique run 
   2. Update (keep-alive) --> check on status 
      1. State (Running, Done, Error, Paused)
      2. TuskScheduler - running, done, error 
      3. Sequencer Frontend - pause, resume 


Next Steps: 
1. Touch base mid-January 

## System Architecture

```plantuml
@startuml
left to right direction

skinparam node{
    backgroundColor<<Module - Sample Processing>> Pink
    backgroundColor<<Module - Sequencer>> Orange
    backgroundColor<<System>> Yellow
}


node "Tusk Node #1" <<Module - Sample Processing>> {
    [SP1] -down- FastAPI_SP1
}

node "Tusk Node #2" <<Module - Sample Processing>>{
    [SP2] -down- FastAPI_SP2
}

node "Tusk Node #3" <<Module - Sequencer>>{
    [SQ1] -down- FastAPI_SQ1
}

node "Tusk Node #4" <<Module - Sequencer>>{
    [SQ2] -down- FastAPI_SQ2
}

node "Tusk Node #5" <<Module - Sequencer>>{
    [SQ3] -down- FastAPI_SQ3
}

node "Tusk Scheduler" <<System>>{
    [TSC] -up- FastAPI_TSC
}

FastAPI_SP1 --> FastAPI_TSC: HTTP
FastAPI_SP2 --> FastAPI_TSC: HTTP
FastAPI_SQ1 --> FastAPI_TSC: HTTP
FastAPI_SQ2 --> FastAPI_TSC: HTTP
FastAPI_SQ3 --> FastAPI_TSC: HTTP


@enduml
```

## Purpose

**The purpose of the tusk scheduler includes the following:**
1. Receive config files from user, parse, validate, and return error messages (configManager):
   1. Allow user to manage saved config files 
   2. Master config file to select which files to load and store top-level protocol
   3. List all stored config files
   4. Allow user to download, update, or delete stored config files 
2. Allow user to manage session and HTTP transactions (sessionManager):
   1. Handle HTTP transactions with modules
   2. Handle configuration of modules
   3. Track current state of module (including connection status)
   4. Manage when module can be sent blocking task (**differentiate between procedural (protocol - physical action) and non-procedular calls in module API**)
      1. Anything under **/conductor/\*** is procedural?
      2. Anything under **/data/\*** is non-procedural? 
   5. Generate function protocol list and await protocol trigger 
      1. Must be able to be start, stopped, and paused
3. Handle scheduling of multiple module units (scheduleManager):
   1. Triggers session manager to begin module protocol
   2. Allows user to pause, resume, and stop module protocol once started
   3. Allows user to specify sequntial intermodule protocol 
      1. User can specify multiple inputs/outputs for a module, what is used is based on soonest availability
   4. Allows user to schedule start of protocols based on time 
   5. Estimates overall system timeline 

## Module vs. System Config

| <font size = "4"> Module Config                                                                                                                                                                                             | <font size = "4"> System Config                                                                                                                                                                  |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Definition of all configurable **components/properties** within a module. The file is used to properly initialize module hardware. The user-defined **protocol and macros** are also defined within this configuration file | Definition of **all modules units** present within the system, each module unit **ipv4 address (ip:port)**, as well as the desired **module-level** config file to be used for that module unit. |




### Example Module-Level Config File 

<font size = "1">

```
[module]
name = "Sample Processing Module"
number = 1
ip_addr = "localhost"

[configuration]
name = "SP Config Test"
version = "0.1.1"
date = "7/12/2023"
author = "Stav Elazar Mittelman" 
description = "Testing sample processing module configuration file." 

[device]
    
    [device.uprocess]

        [device.uprocess.usb_interface]
            serial_number = "ABCDEFG"

        [device.uprocess.valve_manifold]

            [device.uprocess.valve_manifold.M1]
            addr = 10
            P1 = {alias = "A1", type = "AV201"}
            P3 = {alias = "A3", type = "AV201"}
    

            [device.uprocess.valve_manifold.M2]
            addr = 11

        [device.uprocess.syringe_pump]

            [device.uprocess.syringe_pump.S1]
            addr = 12
            volume_ul = 100
            default_flowrate = 500.4
            purge_fill_flowrate = 2000

    
    [device.tec]


        [device.tec.T1]
            usb_interface.serial_number = "ABC123"
            channel = 1
            max_temp = 105
            sampling_period = 200 #ms
            slew_rate = 2.5 #C/s

        [device.tec.T2]
            usb_interface.serial_number = "ABC1H3"
            channel = 2
            max_temp = 90
            sampling_period = 500 #ms
            slew_rate = 2.5 #C/s



[macros]

    [macros.variables]

    [macros.0]
        L0 = {func = "FUNC", param1 = 1, paramn = 100}

    [macros.1] 
        L0 = {func = "HOLD_TEMP", temp = 65, time = 3}
        L1 = {func = "MOVE_FLUID", syringe_select = "S1", fluid_typeVol = {"air" = 10}, output = "p3", OC_Valve = [["A3","open"],["A5","closed"]]}

```
</font>



### Example System-Level Config File 

<font size = "1">

```
[system]
name = "OGRe System #1"

[configuration]
name = "SP Config Test"
version = "0.1.1"
date = "7/12/2023"
author = "Stav Elazar Mittelman" 
description = "System Config" 

[module]
    
    [module.M1]
        ip_addr = "127.0.0.0:10"
        name = "Sample Processing #1"
        number = 1
        module_config_file = "module_config_ex.toml"
        description = "Testing sample processing module configuration file." 

    [module.M2]
        ip_addr = "127.0.0.0:10"
        name = "Sample Processing #2"
        number = 2
        module_config_file = "module_config_ex_2.toml"
        description = "Testing sample processing module configuration file." 


[macros]

    [macros.variables]

    [macros.0]
        L0 = {func = "FUNC", param1 = 1, paramn = 100}

    [macros.1] 
        L0 = {func = "HOLD_TEMP", temp = 65, time = 3}
        L1 = {func = "MOVE_FLUID", syringe_select = "S1", fluid_typeVol = {"air" = 10}, output = "p3", OC_Valve = [["A3","open"],["A5","closed"]]}
```

</font>

## Sequence Diagrams 

### Client Uploads Module Config - Parsing and Validation

```plantuml
@startuml
skinparam actorStyle awesome
actor "User" as user
box "Tusk Scheduler"
participant tuskScheduler as ts
participant configManager as cm
participant tomllib
' participant pydanticModel as pm

user -> ts : Upload config.toml file 
ts -> cm : Pass UploadFile(config.toml)
cm -> cm : return toml_str
note right: UploadFile is only compatible\nwith async read methods. Converting\nto string allows use of native tomllib \npackage

cm -> tomllib: Pass to tomllib.loads(toml_string)

group Parse TOML file [valid TOML]
    tomllib -> cm: Converted toml_string to config_dict
    create "Pydantic Model" as pm
    |||
    cm -> pm: Pass config_dict
    group Validate config_dict [config_dict matches schema]
        |||
        pm -> cm: Return validated config_obj
        cm -> cm: Cache config_obj and\nsave locally config.toml
        cm -> ts: Success: parsed and validated config.toml
        ts -> user: Success: parsed and validated config.toml
    else config_dict does not match schema
        |||
        pm -> cm: Error: config_dict does not match schema
        cm -> cm: delete config.toml and config_str
        cm -> ts: Error: config_dict does not match schema
        ts -> user: Error: config_dict does not match schema
        end

    
else invalid TOML
    tomllib -> cm: Error: invalid TOML file
    cm -> ts: Error: invalid TOML file
    ts -> user: Error: invalid TOML file
    end

@enduml
```

### Client Uploads Config

# Tusk Scheduler Class Diagram

```plantuml
@startuml
left to right direction
class TS as "TuskScheduler" <<Singleton>>{
    ..Public Attributes..
    {field} +config_manager: ConfigManager
    {field} +session_manager: SessionManager
    {field} +schedule_manager: ScheduleManager
    
}

class CM as "ConfigManager" <<Singleton>>{
    ..Private Attributes..
    {field} -_cached_configs: Dict[str, ConfigObj]

    ..Constructor..
    {method} +ConfigManager(path: str)
    
    ..Public Methods..
    {method} +add(key: str, val: ConfigObj)
    {method} +remove(key: str)
    {method} +list_cached() : List[str]
    {method} +list_saved() : List[str]
    {method} +load_saved(name: str)
    {method} +download_saved(name: str) : TOML File 
}
 

class BaseConfigObj {
    ..Private Attributes..
    {field} -_config_name: str
    {field} -_type: Literal["Module","System"]
    {field} -_description: str

    ..Constructor..
    {method} +ConfigObj(model: Py_Field_Configuration,\n\t\t   config_type: Literal["Module","System"])

    ..Public Methods..
    {method} +get_config_name(): str
    {method} +get_description(): str
    {method} +get_config_type(): Literal["Module","System"]
}

class BaseMacroObj {
    ..Private Attributes..
}

class SM as "SessionManager" <<Singleton>> {
    ..Private Attributes..
    {field} -_sessions: Dict[module_id:str, val: ModuleSession]

    ..Constructor..
    {method} +SessionManager()

    ..Public Methods..
    {method} +add(module_id: str, val: ModuleSession)
    {method} +remove(module_id: str)
    {method} +get_sessions(): Dict[module_id:str, val: ModuleSession]
    {method} +ping_all(): Dict[module_id:str, status:bool]
    ==
    
}

class ModuleSession {
    ..Private Attributes..
    {field} -_ip_addr: str
    {field} -_module_id: str
    {field} -_api_path: str
    {field} -_status: bool
    {field} -_configured: bool

    ..Constructor..
    {method} +ModuleSession(ip_addr: str, module_id: str, api_path: str)

    ..Public Methods..
    {method} +get_ip_addr(): str
    {method} +get_module_id(): str
    {method} +get_api_path(): str
    {method} +get_status(): bool
    {method} +get_configured(): bool
    ==
    {method} +ping(): bool
    {method} +get_api(relative_path: str): Response
    {method} +post_api(relative_path: str, request_body: Py_Model): Response 
}

class ScheduleManager <<Singleton>> {
    ..Private Attributes..
    {field} -_schedules
}

class IntermoduleSchedule {
    ..TBD..
}



CM::cached_configs "1" o-- "*" ConfigObj
TS::config_manager "1" o-- "1" CM
TS::session_manager "1" o-- "1" SM
SM::_sessions "1" o-- "*" ModuleSession
TS::schedule_manager "1" o-- "*" ScheduleManager
ScheduleManager::_schedules "1" o-- "*" IntermoduleSchedule


 


@enduml
```


```plantuml
@startuml
' left to right direction
class API_Model_Class {
    ..Public Attributes..
    {field} +call_type: Literal["GET", "POST"]
    {field} +func_path: str
    {field} +param: Type[BaseModel]

    ..Constructor..
    {method} +API_Model_Class(call_type: Literal["GET", "POST"],\n\t\t func_path: str,\n\t\t param: Type[BaseModel])
}

class API_Model_Validated_Instance {
    ..Public Attributes..
    {field} +call_type: Literal["GET", "POST"]
    {field} +func_path: str
    {field} +data_json: str 

    ..Constructor..
    {method} +API_Model_Validated_Instance(call_type: Literal["GET", "POST"],\n\t\t func_path: str,\n\t\t data_json: str = None)
}

class API_Macro_Class {
    ..Public Attributes..
    {field} +param: Type[BaseModel]
    {field} +procedural: bool 

    ..Constructor..
    {method} +API_Macro_Class(param: Type[BaseModel],\n\t\t procedural: bool = True)
}


API_Macro_Class <|-- API_Macro_Helper_Validated_Instance


map "macroHelper_API_Dict[str, API_Macro_Class]" as macroHelper_API_Dict {
    MACRO_CALL => API_Macro_Class(param=PyMacroCall),
    MACRO_LOOP =>  API_Macro_Class(param=Py_MacroLoop),
    MACRO_LOG => API_Macro_Class(param=Py_MacroLog, procedural=False)
    MACRO_SLEEP => API_Macro_Class(param=Py_MacroSleep, procedural=False)
}

API_Macro_Class *-- macroHelper_API_Dict::MACRO_CALL
API_Macro_Class *-- macroHelper_API_Dict::MACRO_LOOP
API_Macro_Class *-- macroHelper_API_Dict::MACRO_LOG
API_Macro_Class *-- macroHelper_API_Dict::MACRO_SLEEP

map "uProcess_API_Dict[str, API_Model_Class]" as uProcess_API_Dict {
    REGISTER_DEVICES => API_Model_Class(func_path="/api/conductor/uprocess/register_devices",\n\t\t param=Py_Device,\n\t\t call_type="POST")
    FUNC_STR => API_Model_Class(func_path="/api/path/here",\n\t\t param=Pydantic_Model_Body_Request,\n\t\t call_type=Literal["POST", "GET"])
    ... =>
}

API_Model_Class *-- uProcess_API_Dict::REGISTER_DEVICES
API_Model_Class *-- uProcess_API_Dict::FUNC_STR

object top_API_Dict
uProcess_API_Dict <--top_API_Dict

map ValidatedMacroDict {
    M0 => List[Union[API_Model_Validated_Instance,API_Macro_Helper_Validated_Instance]]
    MN => List[Union[API_Model_Validated_Instance,API_Macro_Helper_Validated_Instance]]
}

API_Macro_Helper_Validated_Instance *-- ValidatedMacroDict::M0
API_Macro_Helper_Validated_Instance *-- ValidatedMacroDict::MN


API_Model_Validated_Instance *-- ValidatedMacroDict::M0
API_Model_Validated_Instance *-- ValidatedMacroDict::MN




class BaseMacroObj {
    ..Private Attributes..
    {field} -_file_name: str
    {field} -_macro_model_dict: json_str
    {field} -_api_dict: Dict[str, API_Model_Class]
    {field} -_macro_helper_dict: Dict[str, API_Macro_Class]
    {field} -_parse_macro_dict: \n\t\tDict[str,List[Union[API_Model_Validated_Instance,API_Macro_Helper_Validated_Instance]]]
    {field} -_converted_macro_dict: \n\t\tDict[str,List[Union[API_Model_Validated_Instance,API_Macro_Helper_Validated_Instance]]]

    ..Constructor..
    {method} +BaseMacroObj(self, file_name:str,\n\t\t, macro_model:Py_Macro_Top,\n\t\t api_dict:Dict[str,API_Model_Class],\n\t\t macro_helper_dict:Dict[str,API_Macro_Class]) -> None

    ..Private Methods..
    {method} -_validate_line(self, macro_line: Dict, macro_num: str, line_num: str) -> \n\t\tUnion[API_Model_Validated_Instance,API_Macro_Helper_Validated_Instance] \n\t\t**Note: Used to validate a hardware-API or macro-API function line.**
    {method} -_parse_macro(self) -> None
    \t\t**Note: Uses self._validate_line() and stores in self._parse_macro_dict.**
    {method} -_recursive_convert_macro_dict -> None
    \t\t**Note: Generates complete potocol by recursivley replacing macro calls/loops.**
    {method} -_display_converted_macro_list -> str

    ..Public Methods..
    {method} +get_macros(self) -> \n\t\tDict[str,List[Union[API_Model_Validated_Instance,API_Macro_Helper_Validated_Instance]]]

}

ValidatedMacroDict <-- BaseMacroObj::_parse_macro_dict
ValidatedMacroDict <-- BaseMacroObj::_converted_macro_dict

class BaseConfigObj {
    ..Private Attributes..
    {field} -_config_name: str
    {field} -_type: Literal["Module","System"]
    {field} -_description: str

    ..Constructor..
    {method} +ConfigObj(model: Py_Field_Configuration,\n\t\t   config_type: Literal["Module","System"])

    ..Public Methods..
    {method} +get_config_name(): str
    {method} +get_description(): str
    {method} +get_config_type(): Literal["Module","System"]
}


top_API_Dict <-- BaseMacroObj::_api_dict

macroHelper_API_Dict <-- BaseMacroObj::_macro_helper_dict


class ModuleConfigObj {
    ..Private Attributes..
    {field} -_val: Py_Top_ModuleConfig **Note: Stores validated module config object.

    ..Constructor..
    {method} +ModuleConfigObj(config_dict: Mapping[str, Any], file_name: str)

    ..Public Methods..
    {method} +get_module_id() -> str
    {method} +get_val() -> Py_Top_ModuleConfig
    {method} +get_device() -> Type[BaseModel]
    {method} +get_device_dict() -> Dict
    {method} +get_device_json() -> json_str
}

BaseConfigObj <|-- ModuleConfigObj
BaseMacroObj <|-- ModuleConfigObj

class SystemConfigObj {
    ..Private Attributes..
    {field} -_val: Py_Top_SystemConfig **Note: Stores validated system config object.

    ..Constructor..
    {method} +SystemConfigObj(config_dict: Mapping[str, Any], file_name: str)

    ..Public Methods..
    {method} +get_system_name() -> str
    {method} +get_val() -> Py_Top_SystemConfig
    {method} +get_module() -> Mapping[int, Py_Field_ModuleSystem]
}

BaseConfigObj <|-- SystemConfigObj
BaseMacroObj <|-- SystemConfigObj

@enduml
```