import protoConfig_1
from deviceRegister import *
from Conductor import *
from loguru import logger
import time

# testrun = devRegistry(config_test)
# res1 = testrun.obj_4VM['M1'].IsOnline()
# logger.success(f'Is Online: {res1}')
# res = testrun.obj_4VM['M1'].CmdGetStatus()
# logger.info(f'CmdGetStatus: {res}')
# valveStat = testrun.obj_4VM['M1'].GetValveStatus(1)
# logger.info(valveStat)
# # logger.info(testrun.obj_4VM.GetPosition(valveStat))

# testrun.obj_4VM['M1'].CmdSetValves(0,1,0,0)
# time.sleep(1)
# testrun.obj_4VM['M1'].CmdSetValves(0,3,0,0)
# time.sleep(1)
# testrun.obj_4VM['M1'].CmdSetValves(0,1,0,0)
# time.sleep(1)
# testrun.obj_4VM['M1'].CmdSetValves(0,3,0,0)
# time.sleep(1)
# testrun.obj_4VM['M1'].CmdSelect(4,1)
# time.sleep(1)
# testrun.obj_4VM['M1'].CmdSelect(4,4)
# time.sleep(1)
# testrun.obj_4VM['M1'].CmdSelect(4,8)

runner = Conductor(protoConfig_1)
runner.MoveFluid({"aIr": 20}, "p2", [("A6", "open")])
print(runner.path_Output)

# a = 2

# logger.info(f'a is in fact: {a}')
