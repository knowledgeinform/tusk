import serial.tools.list_ports

if __name__ == "__main__":
    print("Connected Ports:")
    c = serial.tools.list_ports.comports()
    for port in c:
        print(f"\nDevice: {port.description}")
        print(f"\tPort: {port.device}")
        print(f"\tSerial Number: {port.serial_number}")
        if isinstance(port.pid, int):
            print(f"\tPID: {hex(port.pid)[2:]}")
        if isinstance(port.vid, int):
            print(f"\tVID: {hex(port.vid)[2:]}")
        print(f"\tManufacturer: {port.manufacturer}")
        print(f"\tHWID: {port.hwid}")

    # print(COMPorts.get_device_by_description(description="Arduino Leonardo"))
    # print(COMPorts.get_description_by_device(device="COM3"))
