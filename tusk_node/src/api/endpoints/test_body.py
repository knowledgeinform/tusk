from pydantic import BaseModel
from typing import Mapping, List, Tuple, Union


class Move_Fluid_Request(BaseModel):
    syringeSelect: str
    fluid_typeVol: Mapping[str, int]  # Union[int, float]]
    output: str
    OC_valve: List[Tuple]


if __name__ == "__main__":
    testDict = Move_Fluid_Request(
        syringeSelect="S1",
        fluid_typeVol={"air": 10},
        output="hi",
        OC_valve=[("A1", "open")],
    )

    print(testDict.model_dump_json())
