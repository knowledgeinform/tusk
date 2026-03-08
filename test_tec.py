# tusk/tests/test_tec.py

from tusk_node.src.hardware.tecDriver import MeerstetterTEC
import time
import mecom

print(mecom.__file__)

SERIAL = "DK0FPV2K"
ALIAS = "TEC-1"

print("Creating TEC object...")
tec = MeerstetterTEC(serialnum=SERIAL, alias=ALIAS)

# Wait for connection and init
time.sleep(5)

print("\nEnable Channel 1 (GPIO3)")
tec.set_fan_enable(enable=True, channel=1)
time.sleep(5)

print("\nDisable Channel 1")
tec.set_fan_enable(enable=False, channel=1)
time.sleep(5)

print("\nEnable Channel 1 (GPIO3)")
tec.set_fan_enable(enable=True, channel=1)
time.sleep(5)

print("\nDisable Channel 1")
tec.set_fan_enable(enable=False, channel=1)
time.sleep(5)

print("\nEnable Channel 2 (GPIO4)")
tec.set_fan_enable(enable=True, channel=2)
time.sleep(5)

print("\nDisable Channel 2")
tec.set_fan_enable(enable=False, channel=2)
time.sleep(5)

print("\nEnable Channel 2 (GPIO4)")
tec.set_fan_enable(enable=True, channel=2)
time.sleep(5)

print("\nDisable Channel 2")
tec.set_fan_enable(enable=False, channel=2)

print("\nTest complete.")


# poetry run python tests/test_tec.py
