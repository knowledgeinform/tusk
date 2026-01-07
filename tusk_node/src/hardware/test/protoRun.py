import protoConfig_1, protoConfig_2
import asyncio, time


import os, sys

parent = os.path.abspath("./tusk-sample-processing")
sys.path.insert(1, parent)


print(sys.path)

from src.hardware import Conductor


async def main():
    # protoRun-1 with protoConfig_1 -----------------------------------------------

    # protoRun = Conductor(protoConfig_1)
    #     # Will initialize the devices in protoConfig_1 as part of Condcutor's __init__
    # # await protoRun.MoveFluid('s1',{'air':150},'p2',[('A2','Close'),('A4','open')])        # 201 valve back and forth
    # # await protoRun.MoveFluid('s1',{'h2O':50},'p4',[('A2','Close'),('A4','open')])         # 801 valve selecting
    # await protoRun.MoveFluid('s1',{'air':150},'foobar',[('A2','Close'),('A4','open')])     # port found, not connected
    # # await protoRun.MoveFluid('s1',{'air':150},'blob',[('A2','Close'),('A4','open')])      # port not found

    # # Resetting the valves
    # time.sleep(3)
    # protoRun.devices.obj_4VM['M1'].CmdSetValves(2,2,0,2)
    # protoRun.devices.obj_4VM['M1'].CmdSelect(3,1)

    # protoRun-2 with protoConfig_2 -----------------------------------------------

    protoRun = Conductor(protoConfig_2)
    await protoRun.MoveFluid(
        "s1",
        {"h2O": 50},
        "p3",
        [("A2", "Close"), ("A4", "open"), ("A6", "open"), ("A8", "close")],
    )
    # await protoRun.MoveFluid('s1',{'dna':50},'p3',[('A2','Close'),('A4','open'),('A6','open'),('A8','open')])
    # await protoRun.MoveFluid('s2',{'h2o':50},'p4',[('A6','open'),('A8','CLOSE')])

    # Resetting the valves
    time.sleep(3)
    protoRun.devices.obj_4VM["M1"].CmdSetValves(2, 2, 0, 2)
    protoRun.devices.obj_4VM["M1"].CmdSelect(3, 1)
    # protoRun.devices.obj_4VM['M2'].CmdSetValves(2,2,0,2)
    # protoRun.devices.obj_4VM['M2'].CmdSelect(3,1)


asyncio.run(main())
