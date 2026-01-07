import asyncio
from tusk_node.src.hardware.deviceRegister import devRegistry
from loguru import logger


class valveDriver:
    def __init__(self, devices: devRegistry) -> None:
        self.devices = devices
        self.pos_alias_dict = devices.valve_pos_alias_dict
        self.last_pos_state_dict = {}
        self.last_pos_alias_dict = {}

    async def setAllValves(self, listupl: list[tuple[str, int]]):
        # listupl example: [('A1',"AIR"),('a4',"A3"),('valve 3',"OPEN"),...]

        # listupl_convert = [(valve_alias, self.pos_alias_dict[valve_alias][valve_state]) for valve_alias, valve_state in listupl]

        # converts to: [('A1',1),('a4',3),('valve 3',"OPEN"),...]

        dict_MVS = self.retrieveMVS(listupl)
        MVS_801 = self.retrieveMVS_801(dict_MVS)
        self.portStateUpdate(dict_MVS=dict_MVS)

        # Setting valves
        await self.set201valves(dict_MVS)
        await self.set801valves(MVS_801)

    async def setAllValves_Alias(self, listupl: list[tuple[str, str]]):
        listupl_convert = [
            (valve_alias, self.pos_alias_dict[valve_alias][valve_state])
            for valve_alias, valve_state in listupl
        ]
        await self.setAllValves(listupl=listupl_convert)

    async def setOCValves(self, listupl: list[tuple[str, str]] = None):
        # listupl example: [('A2','OPEN'),('A4','CLOSE'),...]

        # Interpreting and converting open and close to 1 and 3, respectively
        #   from listupl example --> listupl_convert = [('A2',1),('A4',3),...]
        if listupl is None:
            return

        # listupl_convert = [(valve_alias, 1 if valve_state.upper() == 'OPEN' else 3 if valve_state.upper() == 'CLOSE' else 0)
        #                        for valve_alias, valve_state in listupl]

        listupl_convert = [
            (valve_alias, self.pos_alias_dict[valve_alias][valve_state])
            for valve_alias, valve_state in listupl
        ]

        dict_MVS = self.retrieveMVS(listupl_convert)

        try:
            await self.set201valves(dict_MVS)
        except Exception as e:
            logger.exception(e)

        logger.info("Setting OC valve(s) complete.")

    # Retrieve dictionary with manifold alias as key, and a tuple of valve states
    #   as value. Use list from pathfinder or OC_valves to correctly set the states
    def retrieveMVS(self, listupl: list[tuple]):
        # listupl example: [('A1',1),('a4',3),('valve 3',5),...]
        dict_MVS = {}

        for key, val in self.devices.dict_MVA.items():
            valveState = []
            for i in val:
                matchCheck = False
                for j in listupl:
                    if i != None:
                        if i.upper() == j[0].upper():
                            valveState.append(j[1])
                            matchCheck = True

                if matchCheck == False:
                    valveState.append(0)

            # Append 0 even if the port on the manifold is not populated
            while len(valveState) < 4:
                valveState.append(0)

            dict_MVS[key] = tuple(valveState)
        return dict_MVS
        # example: dict_MVS = {'M1': (1,0,7,3),'M2':(4,3,1,0)}

    def retrieveMVS_801(self, dict_MVS: dict):
        dict_MVT = self.devices.dict_MVT
        mvs801_list = []

        for key, val in dict_MVT.items():
            for index, vType in enumerate(val):
                cmdSelect_argList = []
                if vType == "AV801":
                    cmdSelect_argList.append(key)  # append manifold alias to call on
                    cmdSelect_argList.append(
                        index + 1
                    )  # append which port on the manifold the 801 is connected to
                    cmdSelect_argList.append(
                        dict_MVS[key][index]
                    )  # append valve port position
                    mvs801_list.append(tuple(cmdSelect_argList))
                else:
                    cmdSelect_argList = None

        return mvs801_list
        # example: mvs801_list = [('M1',3,7),('M2',1,4),('M2',2,3)] -> (Manifold alias, port on that manifold, port selection on 801-valve)

    async def set201valves(self, dict_MVS: dict):
        self.portStateUpdate(dict_MVS=dict_MVS)
        for key, val in dict_MVS.items():
            self.devices.obj_4VM[key].CmdSetValves(val[0], val[1], val[2], val[3])
            await self.waitTillDone(key)

    async def set801valves(self, mvs801_list: list[tuple]):
        for instruction in mvs801_list:
            self.devices.obj_4VM[instruction[0]].CmdSelect(
                instruction[1], instruction[2]
            )
            await self.waitTillDone(instruction[0])

    # Taking in manifold alias as arguement, and check to see if it is done
    #   with setting the valves
    async def waitTillDone(self, maniAlias: str):
        self.devices.obj_4VM[maniAlias].CmdGetStatus()

        while not self.devices.obj_4VM[maniAlias].IsDone():
            self.devices.obj_4VM[maniAlias].CmdGetStatus()
            await asyncio.sleep(0.2)

    # Update last_pos_dict with the new valve positions
    def portStateUpdate(self, dict_MVS: dict):
        # For first time function call
        if len(self.last_pos_state_dict) == 0:
            self.last_pos_state_dict = dict_MVS
        else:
            current_pos_dict = dict_MVS
            last_position_list = []
            current_position_list = []

            for last_pos_val, current_pos_val in zip(
                self.last_pos_state_dict.values(), current_pos_dict.values()
            ):
                for i in range(len(last_pos_val)):
                    last_position_list.append(last_pos_val[i])
                    current_position_list.append(current_pos_val[i])

            for index, value in enumerate(current_position_list):
                if value == 0:
                    current_position_list[index] = last_position_list[index]

            for keys, val in current_pos_dict.items():
                positionList = []

                for i in range(len(val)):
                    positionList.append(current_position_list[0])
                    current_position_list.pop(0)

                self.last_pos_state_dict[keys] = tuple(positionList)

        self.portAliasUpdate(dict_MVS=self.last_pos_state_dict)

    # Update port position with its aliases
    def portAliasUpdate(self, dict_MVS: dict):

        status_list = []
        type_list = []
        alias_list = []

        for last_pos_val, type_val in zip(
            dict_MVS.values(), self.devices.dict_MVT.values()
        ):
            for i in range(len(last_pos_val)):
                status_list.append(last_pos_val[i])

            for i in range(len(type_val)):
                type_list.append(type_val[i])

        try:
            for i in range(len(status_list)):
                if type_list[i] == "AV201":
                    if status_list[i] == 3:
                        alias_list.append(self.devices.config_Port[i][1])
                    elif status_list[i] == 1:
                        alias_list.append(self.devices.config_Port[i][0])
                    else:
                        alias_list.append(None)

                elif type_list[i] == "AV801":
                    if status_list[i] == 0:
                        alias_list.append(None)
                    else:
                        alias_list.append(
                            self.devices.config_Port[i][status_list[i] - 1]
                        )

            for key in dict_MVS.keys():
                temp_alias_list = []
                for i in range(4):
                    temp_alias_list.append(alias_list[0])
                    alias_list.pop(0)

                self.last_pos_alias_dict[key] = tuple(temp_alias_list)
        except Exception as err:
            logger.error(err)
