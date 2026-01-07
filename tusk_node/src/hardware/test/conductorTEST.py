from loguru import logger
import math
from typing import *

# Sample config
config_Manifold = {"M1": 10, "M2": 13}
config_Valves = (
    (("A1", 201), ("A2", 201), ("A3", 801), ("A4", 201)),
    (("A5", 201), ("A6", 201)),
)
# Current ports configuration
# config_Ports = (
#     ('Air','A3'),
#     ('OPEN', 'CLOSED'),
#     ('A1', 'H2O', False, False, False, 'P2', 'P4', False),
#     ('OPEN', 'CLOSED'),
#     ('OPEN', 'CLOSED'),
#     ('OPEN', 'CLOSED')
# )0
# Test ports configuration (testing when path is on different manifold)
config_Ports = (
    ("Air", "A5"),
    ("OPEN", "CLOSED"),
    ("OPEN", "CLOSED"),
    ("OPEN", "CLOSED"),
    ("A1", "H2O", False, False, False, "P2", "P4", False),
    ("OPEN", "CLOSED"),
)
syrValveCnx = {"S1": "A1"}
config_SyringeVol = 100


# NOT in Conductor Class
def MV_parser(valve_tupl, mani_dict):
    vL_alias = []
    vL_type = []
    MVA_parsed_dict = {}
    MVT_parsed_dict = {}

    for i, j in zip(valve_tupl, mani_dict.keys()):
        for k in range(len(i)):
            vL_alias.append(i[k][0])
            vL_type.append(i[k][1])
        vT_alias = tuple(vL_alias)
        vT_type = tuple(vL_type)
        MVA_parsed_dict[j] = vT_alias
        MVT_parsed_dict[j] = vT_type
        vL_alias = []
        vL_type = []

    return MVA_parsed_dict, MVT_parsed_dict


# NOT in Conductor Class
def VP_parser(valve_tupl, port_tupl):
    VP_parsed_dict = {}

    for i in valve_tupl:
        for j in range(len(i)):
            VP_parsed_dict[i[j][0]] = port_tupl[len(VP_parsed_dict)]

    return VP_parsed_dict


# Retrieve instruction and execute
class Conductor:
    def __init__(self, dict_MVA, config_Valves, dict_VP, dict_SV) -> None:
        self.MVA_dict = dict_MVA
        self.valvesConfig = config_Valves
        self.VP_dict = dict_VP
        self.SV_dict = dict_SV

    def MoveFluid(self, fluid_typeVol: dict, output: str, OC_valve: list[tuple]):
        try:
            for key, val in fluid_typeVol.items():
                fl_Type = key
                fl_Vol = val
        except AttributeError:
            logger.error(
                "Ensure argument 'fluid_typeVol' is a dictionary. Syntax: {fluid type : volume}"
            )

        # Acquiring paths
        path_Intake = self.pathfinder(self.SV_dict, fl_Type, self.VP_dict)
        path_Output = self.pathfinder(self.SV_dict, output, self.VP_dict)
        cycle = self.cycleCheck(fl_Vol)

        # Setting OC valves

        # Moving fluid here
        # while cycle != 0:
        #     # Intake to syringe

    # Retrieve path from syringe valve to target port
    def pathfinder(self, SV_dict: dict, endPort: str, VP_dict: dict):
        path = []
        for i in SV_dict.values():
            start_Valve = i
        current_search = endPort
        last_search = False
        tempTupl = ()

        while current_search != start_Valve:
            tempTupl = self.getKey(current_search, VP_dict)
            last_search = current_search
            current_search = tempTupl[0]

            if current_search == last_search:
                path.insert(0, (405, "POTENTIAL OPEN/CLOSE VALVE TYPE"))
                break
            elif current_search == 404:
                path.insert(0, tempTupl)
                break

            path.insert(0, tempTupl)

        if path[0][0] == 404:
            return logger.error(f"PORT '{endPort}' NOT FOUND")
        elif path[0][0] == 405:
            return logger.warning(f"PORT '{endPort}' FOUND, NOT CONNECTED TO SYRINGE")

        return path

    # Search for target port and return the valve that has the port,
    #   and what index the port is located
    def getKey(self, target: str, arg_dict: dict):
        for key, value in arg_dict.items():
            if target in value:
                index = value.index(target) + 1
                return key, index
            elif target in key:
                return key, value

        error = (404, "ERROR: PORT NOT FOUND")  # get it?
        return error

    # Check if multiple intakes are necessary
    def cycleCheck(self, targetVol: Union[float, int]):
        cycle = 0

        try:
            if targetVol <= (config_SyringeVol * 0.95):
                cycle += 1
            else:
                cycle = math.ceil(targetVol / (config_SyringeVol * 0.95))

            logger.info(f"Number of cycle(s) to move {targetVol}μL: {cycle}")

            return cycle
        except TypeError:
            return logger.error(
                "Target volume is not acceptable. Please enter an integer or float."
            )


# Test run
dict_MVA, dict_MVT = MV_parser(config_Valves, config_Manifold)
dict_VP = VP_parser(config_Valves, config_Ports)

x = Conductor(dict_MVA, config_Valves, dict_VP, syrValveCnx)
print("dict_MVA: ", dict_MVA)
print("dict_MVT: ", dict_MVT)
print("dict_VP: ", dict_VP)
print("dict_SV: ", syrValveCnx)
print("example path: ", x.pathfinder(syrValveCnx, "P2", dict_VP))

# x.MoveFluid({'Air':300},"P2",3)
