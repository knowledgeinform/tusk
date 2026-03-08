from loguru import logger
import math
import asyncio
from typing import *
from tusk_node.src.hardware.deviceRegister import devRegistry
from tusk_node.src.hardware.valveDriver import valveDriver
from tusk_node.src.hardware.syringeDriver import syringeDriver
from models.device_models.device_models_top import Py_Device
from models.api_models.sample_processing_api_models import (
    Py_uSyringe_Status,
    Py_uManifold_Status,
    Py_Valve_Status,
    Py_uProcess_Status,
)


class c_Conductor:
    def __new__(cls):
        if not hasattr(cls, "instance"):
            cls.instance = super(c_Conductor, cls).__new__(cls)
        return cls.instance

    def __init__(self) -> None:
        if not hasattr(self, "initialized"):
            self.devices = None
            self.valveControl = None
            self.syringeControl = None
            self.statusDict_Syringe: Dict[str, Py_uSyringe_Status] = {}
            self.statusDict_Manifold: Dict[str, Py_uManifold_Status] = {}

            self.intakeFlow = None
            self.outtakeFlow = None

            self.initialized = True

    async def register_devices(self, config_file: Py_Device) -> None:
        """Registers devices. If device already registered, will clear devices to release resources and recursivley call itself to re-register the devices.

        Args:
            config_file (Py_Device): _description_
        """

        # devices is None upon initializations. Must be cleared before devices are reinitialized.
        if not isinstance(self.devices, devRegistry):
            logger.info(
                f"No uProcess devices currently registered. Beginning Device registration: {config_file.uprocess}"
            )
            self.devices = devRegistry(
                config_file
            )  # Instantiating devReg class from deviceRegister.py
            self.valveControl = valveDriver(
                self.devices
            )  # Instantiating valveDriver class
            self.syringeControl = syringeDriver(
                self.devices
            )  # Instantiating syringeDriver class

            logger.info("after valve and syringe driver")
            # set default flowrates
            await self.set_Flowrate()

            # setting all valves to default position of position A or 1
            starting_listupl = []
            for i in self.devices.dict_MVA.values():
                for valveAlias in i:
                    starting_listupl.append((valveAlias, 1))
            await self.valveControl.setAllValves(listupl=starting_listupl)
            logger.success("Completed uProcess device registration.")
        else:
            logger.info(
                f"uProcess device registration already exists. Clearing current devices."
            )
            await self.reset_devices()
            await asyncio.sleep(0.1)
            await self.register_devices(config_file=config_file)

    async def reset_devices(self) -> None:
        """Resets the Conductor to the __init__ state so that devices can be re-registered."""

        # Release COM port of EIB
        try:
            self.devices.close()
            logger.debug(
                f"Reset components for uProcess EIB: {self.devices.config_Port}"
            )

        except Exception as err:
            logger.error("Attempted and failed to release COM port of uProcess EIB.")
            logger.exception(err)

        # Return to __init__ state
        delattr(self, "initialized")
        self.__init__()

    async def MoveFluid(
        self,
        syringeSelect: str,
        fluid_typeVol: dict,
        output: str,
        OC_valve: Optional[list[tuple]],
    ):
        logger.info("Start move fluid")
        syringeSelect = syringeSelect.upper()

        try:
            if type(fluid_typeVol) != dict:
                raise Exception(
                    "Ensure argument 'fluid_typeVol' is a dictionary. Syntax: {fluid type : volume})"
                )
            for key, val in fluid_typeVol.items():
                fl_Type = key
                fl_Vol = val
        except Exception as e:
            logger.exception(e)
            
        logger.info("After first try")

        # Check for change in valve presence
        valveChange = self.devices.valveOnlineCheck()
        if valveChange is True:
            logger.warning(f"Conductor: valve is not online!")
        
        logger.info("After valve check")

        # Acquiring paths and cycle check
        path_Intake = self.pathfinder(
            self.valve_pathfinder(syringeSelect, fl_Type), fl_Type
        )
        path_Outtake = self.pathfinder(
            self.valve_pathfinder(syringeSelect, output), output
        )
        logger.debug(f"Intake Path: {path_Intake}")
        logger.debug(f"Outtake Path: {path_Outtake}")
        if path_Intake is None or path_Outtake is None:
            return  # Exit out of function, allowing only the logger.error/warning as the last terminal message (for readibility)
        cycle, maxVoladj = self.cycleCheck(syringeSelect, fl_Vol)
        volRemaining = fl_Vol

        # Setting OC valves
        if OC_valve is not None:
            await self.valveControl.setOCValves(OC_valve)

        # Moving fluid:
        while cycle > 0 and volRemaining > 0:
            # Set valves to intake
            await self.valveControl.setAllValves(path_Intake)

            # Set intake flowrate
            await self.syringeControl.setFlowrate(syringeSelect, self.intakeFlow)

            # Intake to syringe
            # volRemaining = fl_Vol
            
            syr_pos = 0.1
            # logger.warning(f"Last Cycle = Volume remaining: {volRemaining}, syr_pos = {syr_pos}")
            if cycle > 1:
                await self.syringeControl.setVolume(syringeSelect, maxVoladj + 0.1)
                volRemaining -= maxVoladj
                syr_pos = 0.1
                logger.warning(f"Full Cycle = Volume remaining: {volRemaining}, syr_pos = {syr_pos}")
            elif cycle == 1:
                syr_pos = 0.1
                await self.syringeControl.setVolume(syringeSelect, volRemaining + 0.1)
                volRemaining = 0
                logger.warning(f"Last Cycle = Volume remaining: {volRemaining}, syr_pos = {syr_pos}")

            # Set valves to outtake
            await self.valveControl.setAllValves(path_Outtake)

            # Set outtake flowrate
            await self.syringeControl.setFlowrate(syringeSelect, self.outtakeFlow)

            # Empty syringe
            await self.syringeControl.setVolume(syringeSelect, syr_pos)

            cycle -= 1

        logger.success(f'Moving {fl_Vol}μL of {fl_Type} to "{output}" complete.')

    # Performs a Depth-First Search (DFS) using dict_VP as the graph, and taking in argument
    #   of start valve and end port
    def valve_pathfinder(
        self,
        startValve: str,
        endPort: str,
        visited=None,
        valvePath=None,
        valid_endPort=False,
    ):
        start = startValve
        graph = self.devices.dict_VP

        if visited is None:
            visited = set()
        if valvePath is None:
            valvePath = []

            # First start is the valve that the selected syring is connected to
            start = self.devices.syrValveCnx[startValve]

            # Checks for valid endPort at first pathfinder call in the recursion
            valid_endPort = False
            for values in graph.values():
                if values != None:
                    if endPort.upper() in values:
                        if endPort.upper() != "OPEN" and endPort.upper() != "CLOSE":
                            valid_endPort = True
                        elif endPort.upper() == "OPEN" or endPort.upper() == "CLOSE":
                            valid_endPort = True
                            return logger.warning(
                                f"PORT '{endPort}' FOUND, CANNOT ASSIGN PATH DIRECTOR VALVE AS 'endPort'"
                            )
                # for items in values:
                #     if items != None:
                #         if len(values) == 2:
                #             logger.critical(f'in here')
                #             if values[0].upper() == 'OPEN' and values[1].upper() == 'CLOSE':
                #                 return logger.warning(f"PORT '{endPort}' FOUND, NOT CONNECTED TO SYRINGE")
                #         if endPort.upper() == items.upper():
                #             valid_endPort = True
            if valid_endPort == False:
                return logger.error(f"PORT '{endPort}' NOT FOUND")

        visited.add(start.upper())
        valvePath.append(start.upper())

        for values in graph[start]:
            if values != None:
                if endPort.upper() == values.upper():
                    return valvePath

        for neighbor in graph[start]:
            if neighbor != None:
                if (
                    neighbor.upper() not in visited
                    and neighbor.upper() in self.devices.dict_VP.keys()
                ):
                    newValvePath = self.valve_pathfinder(
                        neighbor, endPort, visited, valvePath, valid_endPort
                    )
                    if newValvePath:
                        return newValvePath

        valvePath.pop()
        if valid_endPort:
            return logger.warning(f"PORT '{endPort}' FOUND, NOT CONNECTED TO SYRINGE")
        return None

    def pathfinder(self, valvePath: list, endPort: str):
        path = []
        graph = self.devices.dict_VP
        try:
            if None in valvePath:
                return logger.error(f"VALVE PATH: NONE")
            for ndex, valve in enumerate(valvePath):
                for ndex2, port in zip(range(len(graph[valve])), graph[valve]):
                    if port != None:
                        if valve == valvePath[-1]:
                            if port == endPort.upper():
                                index = ndex2 + 1
                                if len(graph[valve]) == 2 and index == 2:
                                    index = 3
                                path.append((valve, index))
                        else:
                            if port == valvePath[ndex + 1]:
                                index = ndex2 + 1
                                if len(graph[valve]) == 2 and index == 2:
                                    index = 3
                                path.append((valve, index))
                                break

            return path
        except Exception as err:
            # logger.error(f'pathfinder error: {err}') # Uncomment to debug
            return

    # Check if multiple intakes are necessary
    def cycleCheck(self, whichSyringe: str, targetVol: Union[float, int]):
        cycle = 0
        adjustedMax = self.devices.syrMaxVol[whichSyringe] * 0.95

        try:
            if targetVol <= adjustedMax:
                cycle += 1
            else:
                cycle = math.ceil(targetVol / adjustedMax)

            logger.info(f"Number of cycle(s) to move {targetVol}μL: {cycle}")

            return cycle, adjustedMax

        except TypeError:
            return logger.error(
                "Target volume is not acceptable. Please enter an integer or float (decimal)."
            )

    # Allows user to set intake and outtake flowrate of the syringe used in MoveFluid during MoveFluid
    async def set_Flowrate(self, inFlow=None, outFlow=None):
        if inFlow == None and outFlow == None:
            self.intakeFlow = self.syringeControl.flowrate
            self.outtakeFlow = self.syringeControl.flowrate
        elif inFlow != None and outFlow == None:
            self.intakeFlow = inFlow
            self.outtakeFlow = self.syringeControl.flowrate
        elif inFlow == None and outFlow != None:
            self.intakeFlow = self.syringeControl.flowrate
            self.outtakeFlow = outFlow
        else:
            self.intakeFlow = inFlow
            self.outtakeFlow = outFlow

    async def status_uSyringe(self) -> Optional[Dict[str, Py_uSyringe_Status]]:
        try:
            if self.devices is not None:
                if len(self.devices.obj_Syringe.keys()) > 0:
                    for alias in self.devices.obj_Syringe.keys():
                        self.devices.obj_Syringe[alias].CmdGetStatus()
                        self.statusDict_Syringe[alias] = Py_uSyringe_Status(
                            syringe_alias=alias,
                            enabled=self.devices.obj_Syringe[alias].IsOnline(),
                            connected_valve=self.devices.syrValveCnx[alias],
                            current_volume=self.devices.obj_Syringe[
                                alias
                            ].CmdGetVolume(),
                            intake_flowrate=self.intakeFlow,
                            outtake_flowrate=self.outtakeFlow,
                        )

                    return self.statusDict_Syringe
                else:
                    return None
            else:
                return None

        except Exception as err:
            logger.exception(err)
            return None

    async def status_uManiValve(self) -> Optional[Dict[str, Py_uManifold_Status]]:
        try:
            if self.devices is not None:
                if len(self.devices.obj_4VM.keys()) > 0:
                    # logger.error('in if statement')
                    for maniAlias in self.devices.obj_4VM.keys():

                        self.devices.obj_4VM[maniAlias].CmdScanValves()

                        GatherValveStatus = [
                            (
                                self.devices.dict_MVA[maniAlias][0],
                                (
                                    True
                                    if not self.devices.obj_4VM[maniAlias].V1Missing
                                    else False
                                ),
                                self.devices.dict_MVT[maniAlias][0],
                            ),
                            (
                                self.devices.dict_MVA[maniAlias][1],
                                (
                                    True
                                    if not self.devices.obj_4VM[maniAlias].V2Missing
                                    else False
                                ),
                                self.devices.dict_MVT[maniAlias][1],
                            ),
                            (
                                self.devices.dict_MVA[maniAlias][2],
                                (
                                    True
                                    if not self.devices.obj_4VM[maniAlias].V3Missing
                                    else False
                                ),
                                self.devices.dict_MVT[maniAlias][2],
                            ),
                            (
                                self.devices.dict_MVA[maniAlias][3],
                                (
                                    True
                                    if not self.devices.obj_4VM[maniAlias].V4Missing
                                    else False
                                ),
                                self.devices.dict_MVT[maniAlias][3],
                            ),
                        ]

                        valveStatus = []

                        for i in range(len(GatherValveStatus)):
                            valveStatus.append(
                                Py_Valve_Status(
                                    valve_alias=GatherValveStatus[i][0],
                                    online=GatherValveStatus[i][1],
                                    type=GatherValveStatus[i][2],
                                    position=self.valveControl.last_pos_state_dict[
                                        maniAlias
                                    ][i],
                                    position_alias=self.valveControl.last_pos_alias_dict[
                                        maniAlias
                                    ][
                                        i
                                    ],
                                )
                            )

                        self.statusDict_Manifold[maniAlias] = Py_uManifold_Status(
                            manifold_alias=maniAlias,
                            enabled=self.devices.obj_4VM[maniAlias].IsOnline(),
                            P1=valveStatus[0],
                            P2=valveStatus[1],
                            P3=valveStatus[2],
                            P4=valveStatus[3],
                        )

                        return self.statusDict_Manifold
                    else:
                        return None
            else:
                return None

        except Exception as err:
            logger.exception(err)

    async def uProcessStatus(self) -> Py_uProcess_Status:
        syringeDict = await self.status_uSyringe()
        logger.trace(f"Syringe Dict: {syringeDict}")
        uManifoldDict = await self.status_uManiValve()
        logger.trace(f"Manifold Dict: {uManifoldDict}")

        return Py_uProcess_Status(uManifold=uManifoldDict, uSyringe=syringeDict)


# '''
# EXPORTS:
# '''

# cdtr = c_Conductor()
