# Tusk Node Devices


## Implementation

### 1. Constraints:
   1. ASYNC - compatible with Python asyncio
   2. INITIALIZATION - must be able to reinitialize devices and communication multiple times
   3. ERROR HANDLING - device errors should be reported using Exceptions. Exceptions should be caught if non-critical/from lower-level driver and logged; if critical, the exception should be caught at the API function and report failure. 
   4. TYPED - function arguments and returns should be type-annotated, Pydantic models should be used for any functions exposed to the API. 
   
### 2. Config Files: 
   1. **Device Config Model** - defines the different options when adding a device to a module_config file. Re-use lower-level models when applicable such as Py_USBInterface. 

   ![alt text](images/tusk_node_device_requirements/image-1.png)

   2. **Parse Device Config Model Function** - function used to parse a converted TOML dict for devices in the device family. Found devices are validated using a pydantic model and finally a single dict/model is returned for the device family. 
   
   ![alt text](images/tusk_node_device_requirements/image-2.png)
   
   3. **Add Device Models/Parsing** - the device model and parsing function must be added to device_models_top.py. The device family should be added as a key:value pair and type-annotated either as a Pydantic model or a Mapping[str, Pydantic Model]. The parsing function should be added to parse_config_devices(config: Dict[str, Any]) in its own try-catch. 

   ![alt text](images/tusk_node_device_requirements/image-3.png)

### 3. Device Driver: 
   1. **Manager Class** - all devices in the device family should be accesible and managed through a single class. The class should follow the singleton pattern using the \_\_new__ and \_\_init__ dunder methods. Please note that upon calling the constructor of any class, the \_\_new__ dunder method is called followed by the \_\_init__ method. Any initialization done in the \_\_init__ method must be protected by an if statement from reoccuring. 
   
   ![alt text](images/tusk_node_device_requirements/image-4.png)

   2. **register_devices(config_file: Py_Device) and clear_devices()** - initializes and configures all hardware based on user-uploaded configuration file. This method must be able to be called multiple times to reinitialize hardware. On subsequent calls to the register_devices method, the clear_devices() method should be used to release all devices resources (e.g. COM ports) and all long-running async tasks run by the TaskManager should be cancelled for each device. Finally, the clear_devices() method should fully reset the instance of the manager class to initial conditions by calling the \_\_init__ dunder method. One method of making register_devices() perform reinitialization is to make a recursive call to itself after clearing devices. 
   
   ![alt text](images/tusk_node_device_requirements/image-5.png)

   3. **status() -> Optional[Dict/Pydantic Model]** - returns the current status of all devices of the manager class. The return type should be Optional, and either an entire Pydantic model if multiple device types exist in the same device family, or a Dict of Pydantic models of individual device. If a device is disconnected, this information should be logged, but the status tasks run by the scheduler should not fail! The manager is responsible for providing up-to-date access to each devices status information. 

   ![alt text](images/tusk_node_device_requirements/image-6.png)

### 4. Device API:
   1. General Notes:
      1. 
   2. API Endpoints:
      1. **/** - root endpoint to test pinging Tusk Node. 
      2. **/api/[device_service]/register_devices** - each device must expose a /register_devices endpoint that accepts a Py_Device model that allows the Tusk Scheduler to initialize all devices defined in the selected module config file. 
   
      ![alt text](images/tusk_node_device_requirements/image-7.png)

      3. **/api/[device_service]/status** - returns all the status information validated as a pydantic model. 

      ![alt text](images/tusk_node_device_requirements/image-8.png)

      4. **/api/[device_service]/[macro_function]** - provides endpoint to accept macro_function requests. If succesful, these endpoints return an HTTP_202_ACCEPTED code. The Tusk Scheduler is then responsible for pinging the macro status (see following endpoint) to determine the current state of the executing macro function. No more than a single macro_function can be executed at a time. 

      ![alt text](images/tusk_node_device_requirements/image-9.png)

      5. **/api/macro/get_status -> API_Response_GetStatus** - regularly polled by the Tusk Schedular to determine execution status of currently running macro. API_Response_GetStatus consists of an enum MacroState (IDLE, ACTIVE, ERROR, DONE), the currently running macro function as a str path, and finally any errors as a str. 

      ![alt text](images/tusk_node_device_requirements/image-10.png)

      ![alt text](images/tusk_node_device_requirements/image-11.png)

      6. **/api/macro/clear_error** - if an error occurs during the scheduled macro_function coroutine, it must be cleared using this endpoint. An example of an error is attempted to schedule another macro_function to execute even if one is already running. 

      ![alt text](images/tusk_node_device_requirements/image-12.png)

