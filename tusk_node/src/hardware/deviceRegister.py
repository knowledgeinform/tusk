from loguru import logger
import asyncio
import time
from uProcess_x64 import *
from models.device_models.device_models_top import Py_Device
from models.device_models.uprocess_models import Py_ValveModel
from utils.abstractDrivers import PortRouter
from typing import Literal, List, Optional


class devRegistry:

    # __init__ to parse through config text file
    def __init__(self, config_file: Py_Device):

        # ------------------------- Instantiating EIB Object -------------------------

        self.eib = CEIB()

        self.valve_pos_alias_dict = self.generateValvePosAliasDict(device=config_file)
        print(self.valve_pos_alias_dict)

        eib_serial = config_file.uprocess.usb_interface.serial_number
        print(eib_serial)

        eib_COMport = PortRouter(serial_number=eib_serial).port
        eib_COMport = int(eib_COMport[3:])

        res_EIB = self.eib.InitConnection(eib_COMport)
        if res_EIB == 0:
            logger.info(f"EIB InitConnection status: {res_EIB}")
            logger.success("EIB Initialization: Success!")
            # time.sleep(1.5)
        else:
            if res_EIB == -15:
                raise Exception(
                    f"EIB InitConnection status: {res_EIB} - Check if EIB is plugged in"
                )
            else:
                raise Exception(
                    f"EIB InitConnection status: {res_EIB}"
                    "\nError Code Troubleshoot:"
                    "\n-1: Couldn't open com port"
                    "\n-2: Couldn't configure com port"
                    "\n-3: Couldn't read com port state"
                    "\n-4: Couldn't configure com port"
                    "\n-5: Couldn't set timeouts"
                    "\n-9: Exception thrown opening com port"
                )

        # ------------------------- Instantiating 4VM Object(s) -------------------------
        ### TASK: Read from config file how many manifolds, how many valves, and port alias in each valves
        vm_dict = config_file.uprocess.valve_manifold

        valve_manifold_dict = {key: vm_dict[key].addr for key in vm_dict.keys()}
        self.config_4VM = valve_manifold_dict
        # Retrieve manifold name/alias and address, collected as a dictionary with manifold alias as key and manifold address as value
        #   Example: Manifold = {'M1':12,'M2':18} ; where 'M1' is the alias for the first 4VM manifold, and it is on address 12

        def parseValveType(type: Literal["AV201", "AV801"]) -> int:
            if type == "AV201":
                return 201
            elif type == "AV801":
                return 801
            else:
                return 0

        valveList = []
        for key in vm_dict.keys():
            vm_inst = vm_dict[key]
            p1 = (vm_inst.P1.alias, vm_inst.P1.type)
            p2 = (vm_inst.P2.alias, vm_inst.P2.type)
            p3 = (vm_inst.P3.alias, vm_inst.P3.type)
            p4 = (vm_inst.P4.alias, vm_inst.P4.type)
            ports = (p1, p2, p3, p4)
            valveList.append(ports)
        self.config_Valves = tuple(valveList)
        # Retrieve valve type and alias on which port, collected as a tuple of tuples of tuples.
        #   Example: valveTupl = ( (('A1',201),('A2',201),('A3',801),('A4',201)), (('A5',201),('A6',201)) )
        #   Accessing: tup[x][y][z] -> x: manifold, y: manifold port, z: [0]alias/[1]type

        def checkNone(inList: List[str]) -> List[str]:
            noneList = []
            for item in inList:
                if item == "NONE":
                    noneList.append(None)
                else:
                    noneList.append(item)

            return noneList

        portsList = []
        for key in vm_dict.keys():
            vm_inst = vm_dict[key]
            portsList.append(tuple(checkNone(vm_inst.P1.ports)))
            portsList.append(tuple(checkNone(vm_inst.P2.ports)))
            portsList.append(tuple(checkNone(vm_inst.P3.ports)))
            portsList.append(tuple(checkNone(vm_inst.P4.ports)))
        self.config_Port = tuple(portsList)
        # Retrieve valves' port aliases, collected as a tuple of tuples. Where element 1 contains a tuple of the port aliases of the valve on port 1 of maniport 1, and element 5 contains the port aliases of the valve on port 1 of maniport 2.
        #   Example: portTupl = ( ('Air','A2'),('A1',nul,nul,nul,'H2O',nul,nul,'P2'),etc... )

        self.obj_4VM = {}
        self.dict_valveOnline = {}
        for i, j in self.config_4VM.items():
            self.obj_4VM[i.upper()] = self.eib.New4VM(j)
            self.dict_valveOnline[i.upper()] = None

        # Parsing config
        self.dict_MVA, self.dict_MVT = self.MV_parser(
            self.config_Valves, self.config_4VM
        )
        self.dict_VP = self.VP_parser(
            self.config_Valves, self.portAliasUpper(self.config_Port)
        )

        # Manifold online check
        self.online4VM_check()
        self.valveOnlineCheck()

        # ------------------------- Instantiating Syringe Object(s) -------------------------
        syringeDict = config_file.uprocess.syringe_pump

        self.config_SPS01 = {
            alias: syringeDict[alias].addr for alias in syringeDict.keys()
        }
        # Retrieve Syringe alias and address, collected as a dictionary with syringe alias as key and syringe address as value
        # expecting {Alias:Addr}

        self.obj_Syringe = {}
        for i, j in self.config_SPS01.items():
            self.obj_Syringe[i.upper()] = self.eib.NewSPS01(j)

        syrValveCnxDict = config_file.uprocess.syringe_valve_connection
        self.syrValveCnx = {}
        for key, val in syrValveCnxDict.items():
            self.syrValveCnx[key.upper()] = val.upper()
            # Retrieve a dictionary with syringe alias as keys, and valve alias, which the syringe is connected to, as values

        # Syringe online check
        self.syringeOnlineCheck()

        self.syrMaxVol = {}
        for key in self.obj_Syringe.keys():
            self.syrMaxVol[key] = self.obj_Syringe[key].GetMaxVolume()
            # Retrieve a dictionary with syringe alias as keys, and their max volume as values

        self.syrMinMaxFlowrate = {}
        for key in self.obj_Syringe.keys():
            minMaxFlowrate = []
            minMaxFlowrate.append(self.obj_Syringe[key].GetMinFlowrate())
            minMaxFlowrate.append(self.obj_Syringe[key].GetMaxFlowrate())
            self.syrMinMaxFlowrate[key] = tuple(minMaxFlowrate)
            # Retrieve a dictionary with syringe alias as keys, and their (min, max) flowrates tuple as values

    def close(self):
        """Releases the COM port of the EIB interface."""
        self.eib.CloseConnection()

    def generateValvePosAliasDict(self, device: Py_Device):
        """Generates a dictionary structed as follows:

        {"A1": {"OPEN": 1, "CLOSED": 3},
         "A3": {"AIR": 1, "A2": 3}}


        Args:
            device (Py_Device): _description_
        """
        v_dict = {}
        manifolds = device.uprocess.valve_manifold

        def parseValve(valve: Optional[Py_ValveModel]):
            if isinstance(valve, Py_ValveModel):
                print("HELLOW WORKD!")
                d = {}
                d["type"] = valve.type
                for idx, port in enumerate(valve.ports):
                    if valve.type == "AV201":
                        if idx == 0:
                            d[port] = 1
                        else:
                            d[port] = 3
                    elif valve.type == "AV801":
                        if port.upper() != "NONE":
                            d[port] = idx + 1
                return d
            else:
                return None

        for mani_alias in manifolds.keys():
            mani = manifolds[mani_alias]
            v_dict[mani.P1.alias] = parseValve(valve=mani.P1)
            v_dict[mani.P2.alias] = parseValve(valve=mani.P2)
            v_dict[mani.P3.alias] = parseValve(valve=mani.P3)
            v_dict[mani.P4.alias] = parseValve(valve=mani.P4)

        return v_dict

    def online4VM_check(self):
        """Check to see if manifold is online. If not, provide warning, and remove offline manifold"""
        # Checking to see if manifold is online
        online4VM_counter = 0
        failed4VM = []
        for key in self.obj_4VM.keys():
            # Checking if manifold is online
            if self.obj_4VM[key] == None:
                res_4VM = False
                failed4VM.append(key)
                logger.warning(f"Manifold online status: {key} - {res_4VM}")
                # time.sleep(1)
            else:
                res_4VM = self.obj_4VM[key].IsOnline()
                logger.info(f"Manifold online status: {key} - {res_4VM}")
                if res_4VM == True:
                    online4VM_counter += 1  # Update counter if online check succeeds
                else:
                    logger.error(
                        f"Unknown error on manifold. Verify connections are secured properly."
                    )
                # time.sleep(1)

        # Reporting to user after check, removing offline manifolds to ensure the rest of the algo can run without errors
        if online4VM_counter == len(self.obj_4VM.keys()):
            logger.success("4VM(s) Initialization: Success!")
        else:
            # Remove any failed online checks from the dictionary to ensure that the online 4VMs can still be utilized
            logger.warning(
                f"4VM(s) initialization: FAILED. Please inspect the following manifold(s):"
            )
            for item in failed4VM:
                self.obj_4VM.pop(item)
                self.dict_MVA.pop(item)
                self.dict_MVT.pop(item)
                self.dict_valveOnline.pop(item)
                logger.warning(f"{item} - addr: {self.config_4VM[item]}")

            logger.warning(
                f"Removing failed 4VM(s) from working devices. Current usable 4VM(s):"
            )
            for item in self.obj_4VM.keys():
                logger.warning(f"{item} - addr: {self.config_4VM[item]}")

            logger.warning(f'If acceptable, proceed. If not, re-run "Device Register"')

    def valveOnlineCheck(self):
        """Check to see if valves in manifold is missing and in accordance with user's config. If not, provide warning

        Returns:
            Updates: update whether any valve status have changed
        """
        stateChange = False

        # Using valveOnlineCheck from __init__ to determine whether valve presence statements are required for initialized 4VMs
        for key in self.dict_valveOnline.keys():
            # Valve onlince check at initial device registration
            if self.dict_valveOnline[key] == None:
                valveMissingCheck = []
                self.obj_4VM[key].CmdScanValves()
                valveMissingCheck.append(self.obj_4VM[key].V1Missing)
                valveMissingCheck.append(self.obj_4VM[key].V2Missing)
                valveMissingCheck.append(self.obj_4VM[key].V3Missing)
                valveMissingCheck.append(self.obj_4VM[key].V4Missing)
                self.dict_valveOnline[key] = valveMissingCheck

                for i, j, k in zip(self.dict_MVA[key], valveMissingCheck, range(4)):
                    if j == True and i != None:
                        logger.warning(
                            f'Valve "{i}", on {key} port {k+1}, is missing. Please inspect connection.'
                        )
                    elif j == True and i == None:
                        logger.info(f"Port {k+1} of manifold {key} - unused")
                    elif j == False and i != None:
                        logger.success(
                            f'Valve "{i}", on {key} port {k+1}, is detected and accounted for'
                        )
                    elif j == False and i == None:
                        logger.warning(
                            f"A valve on {key} port {k+1} is detected, and not currently in config"
                        )

            # Valve online check at anytime after initial device registration
            else:
                valveMissingCheck = []
                self.obj_4VM[key].CmdScanValves()
                valveMissingCheck.append(self.obj_4VM[key].V1Missing)
                valveMissingCheck.append(self.obj_4VM[key].V2Missing)
                valveMissingCheck.append(self.obj_4VM[key].V3Missing)
                valveMissingCheck.append(self.obj_4VM[key].V4Missing)

                for i, j, k, l in zip(
                    self.dict_MVA[key],
                    valveMissingCheck,
                    range(4),
                    self.dict_valveOnline[key],
                ):
                    if j != l:
                        while k == 0:
                            logger.error(
                                "Changes detected in valve presence. Stopping MoveFluid."
                            )
                            break
                        if j == True and i != None:
                            logger.warning(
                                f'Valve "{i}", on {key} port {k+1}, is missing. Please inspect connection.'
                            )
                        elif j == True and i == None:
                            logger.info(f"Port {k+1} of manifold {key} - unused")
                        elif j == False and i != None:
                            logger.success(
                                f'Valve "{i}", on {key} port {k+1}, is detected and accounted for'
                            )
                        elif j == False and i == None:
                            logger.warning(
                                f"A valve on {key} port {k+1} is detected, and not currently in config"
                            )

                        stateChange = True
                        # time.sleep(0.5)

                if stateChange == False:
                    logger.info(
                        f"No change detected in valves presence. Continuing procedure."
                    )
                    # time.sleep(1)

                self.dict_valveOnline[key] = valveMissingCheck

        return stateChange

    def syringeOnlineCheck(self):
        """Syringe Online Check
        Check to see if syringe is online. If not, provide warning and remove offline syringe.
        """
        onlineSyr_counter = 0
        failedSyr = []
        for key in self.obj_Syringe.keys():
            if self.obj_Syringe[key] == None:
                res_Syr = False
                failedSyr.append(key)
                logger.warngin(f"Syringe online status: {key} - {res_Syr}")
                # time.sleep(1)
            else:
                res_Syr = self.obj_Syringe[key].IsOnline()
                logger.info(f"Syringe online statu: {key} - {res_Syr}")
                if res_Syr == True:
                    onlineSyr_counter += 1
                else:
                    logger.error(
                        f"Unknown error on syringe. Verify connections are secured properly."
                    )
                # time.sleep(1)

        if onlineSyr_counter == len(self.obj_Syringe.keys()):
            logger.success("Syringe(s) Initialization: Success!")
        else:
            # Remove any failed online checks from the dictionary to ensure that the ones that are online can still be utilized
            logger.warning(
                f"Syringe(s) Initialization: FAILED. Please inspect the following syringe(s):"
            )
            for item in failedSyr:
                self.obj_Syringe.pop(item)
                self.syrValveCnx.pop(item)
                logger.error(f"{item} - addr: {self.config_SPS01p[item]}")

            logger.warning(
                f"Removing failed Syringe(s) from working devices. Current usable Syringe(s):"
            )
            for item in self.obj_Syringe.keys():
                logger.warning(f"{item} - addr: {self.config_SPS01p[item]}")

            logger.warning(f'If acceptable, proceed. If not, re-run "Device Register"')
            # time.sleep(1.5)

    # Parse through config_Valves and config_4VM tuples from config text file, and provide a dictionary with manifold as key, and a tuple of valve alias/type as value, MVA/MVT respectively
    # 'unzip' config_Valves into two tuples, one for just Aliases, and another for just the types. Assign those created tuples into the values of MVA_parsed and MVT_parsed dictionaries; return dictionaries
    def MV_parser(self, valve_tupl: tuple, mani_dict: dict):
        vL_alias = []
        vL_type = []
        MVA_parsed_dict = {}
        MVT_parsed_dict = {}

        for i, j in zip(valve_tupl, mani_dict.keys()):
            for k in range(len(i)):
                if i[k] == None:
                    vL_alias.append(None)
                    vL_type.append(None)
                else:
                    vL_alias.append(i[k][0])
                    vL_type.append(i[k][1])
            vT_alias = tuple(vL_alias)
            vT_type = tuple(vL_type)
            MVA_parsed_dict[j.upper()] = vT_alias
            MVT_parsed_dict[j.upper()] = vT_type
            vL_alias = []
            vL_type = []

        return MVA_parsed_dict, MVT_parsed_dict

    # Parse through config_Valves and config_Port tuples from config text file, and provide a dictionary with valve alias as key, and tuple of port aliases as value
    def VP_parser(self, valve_tupl: tuple, port_tupl: tuple):
        VP_parsed_dict = {}

        for i in valve_tupl:
            for j in range(len(i)):
                if i[j] == None:
                    VP_parsed_dict[i[j]] = None
                else:
                    VP_parsed_dict[i[j][0].upper()] = port_tupl[len(VP_parsed_dict)]

        return VP_parsed_dict

    def portAliasUpper(self, port_tupl: tuple):
        configPortsUpper = []
        for i in self.config_Port:
            portsUpper = []
            if i == None:
                configPortsUpper.append(None)
            else:
                for j in i:
                    if j != None:
                        portsUpper.append(j.upper())
                    else:
                        portsUpper.append(j)
                configPortsUpper.append(tuple(portsUpper))

        return tuple(configPortsUpper)
