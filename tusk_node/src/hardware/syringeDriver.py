import asyncio
from typing import *
from tusk_node.src.hardware.deviceRegister import devRegistry
from loguru import logger


class syringeDriver:
    default_flowrate = 1000  # default flowrate

    def __init__(self, devices: devRegistry) -> None:
        self.devices = devices
        self.flowrate = syringeDriver.default_flowrate

    async def isDone(self, syrSelect: str):
        self.devices.obj_Syringe[syrSelect].CmdGetStatus()  # Updating the check
        return self.devices.obj_Syringe[syrSelect].IsDone()

    # def isOnline(self) -> None:
    #     for key in self.devices.obj_Syringe.keys():
    #         res = self.devices.obj_Syringe[key].IsOnline()
    #         logger.info(f'Syringe online status: {key} - {res}')

    def validVolume(self, vol: Union[int, float]) -> bool:
        return vol >= 0.1

    async def setFlowrate(self, syrSelect: str, flowrate: Union[int, float]) -> bool:
        try:
            if not (
                flowrate > self.devices.syrMinMaxFlowrate[syrSelect][0]
                and flowrate < self.devices.syrMinMaxFlowrate[syrSelect][1]
            ):
                raise Exception(
                    logger.error(
                        f"SPS01 Syringe {syrSelect}: Flowrate selected is not within valid bounds (Min: {self.devices.syrMinMaxFlowrate[syrSelect][0]}, Max: {self.devices.syrMinMaxFlowrate[syrSelect][1]})"
                    )
                )
            self.flowrate = flowrate
            self.devices.obj_Syringe[syrSelect].CmdSetFlowrate(self.flowrate)
            logger.info(f"SPS01 Syringe {syrSelect} flowrate: {flowrate} μL/min")
            return True
        except Exception as e:
            print(e)
            self.flowrate = self.devices.syrMinMaxFlowrate[syrSelect][0]
            self.devices.obj_Syringe[syrSelect].CmdSetFlowrate(self.flowrate)
            logger.info(
                f"Defaulting SPS01 Syringe {syrSelect} to its minimum flowrate: {self.devices.syrMinMaxFlowrate[syrSelect][0]} μL/min"
            )
            return False

    async def setVolume(self, syrSelect: str, targetVol: Union[int, float]):
        syr = syrSelect.upper()

        try:
            if not self.validVolume(targetVol):
                raise Exception(
                    logger.error(
                        f"Target volume {targetVol}μL is below minimum required of 0.1μL."
                    )
                )

            self.devices.obj_Syringe[syr].CmdMoveToVolume(targetVol)

            while await self.isDone(syr) is False:
                await asyncio.sleep(0)

            logger.info(f"SPS01 Syringe {syrSelect} is at {targetVol-.1}μL.")
        except Exception as e:
            logger.exception(e)
