# Tusk Scheduler Documentation

## System Architecture

```plantuml
@startuml
left to right direction

skinparam node{
    backgroundColor<<Module>> Pink
    backgroundColor<<System>> Yellow
}


node "Tusk Sample Processing #1" <<Module>> {
    [SP1] -down- FastAPI_SP1
}

node "Tusk Sample Processing #2" <<Module>>{
    [SP2] -down- FastAPI_SP2
}

node "Tusk Sequencer #1" <<Module>>{
    [SQ1] -down- FastAPI_SQ1
}

node "Tusk Sequencer #2" <<Module>>{
    [SQ2] -down- FastAPI_SQ2
}

node "Tusk Sequencer #3" <<Module>>{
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
    {field} -_save_path: str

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
 

class ConfigObj {
    ..Private Attributes..
    {field} -_config_name: str
    {field} -_module_id: int
    {field} -_type: Literal["Module","System"]
    {field} -_val: Pydantic Model

    ..Constructor..
    {method} +ConfigObj(id: str,\n\t\t    type: Literal["Module","System"],\n\t\t    val: Py_Config)

    ..Public Methods..
    {method} +get_config_id(): str
    {method} +get_module_id(): str
    {method} +get_type(): Literal["Module","System"]
    {method} +get_val(): Pydantic Model 
    {method} +get_dict(): Dict
    {method} +get_json(): Dict[JSON]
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
