import serial.tools.list_ports

# comlist = serial.tools.list_ports.comports()
# connected = []
# for element in comlist:
#     connected.append(element)
# print(f"Connected COM ports: {connected}")


class COMPorts:

    def __init__(self, data: list):
        self.data = data

    @classmethod
    def get_com_ports(cls):
        data = []
        ports = list(serial.tools.list_ports.comports())

        for port_ in ports:
            obj = Object(
                data=dict(
                    {
                        "device": port_.device,
                        "description": port_.description.split("(")[0].strip(),
                        "serial_number": port_.serial_number,
                        "manufacturer": port_.manufacturer,
                    }
                )
            )

            data.append(obj)

        return cls(data=data)

    @staticmethod
    def get_description_by_device(device: str):
        for port_ in COMPorts.get_com_ports().data:
            if port_.device == device:
                return port_.description

    @staticmethod
    def get_device_by_description(description: str):
        for port_ in COMPorts.get_com_ports().data:
            if port_.description == description:
                return port_.device


class Object:
    def __init__(self, data: dict):
        self.data = data
        self.device = data.get("device")
        self.description = data.get("description")
        self.serial_number = data.get("serial_number")
        self.manufacturer = data.get("manufacturer")


if __name__ == "__main__":
    print("Connected Ports:")
    for port in COMPorts.get_com_ports().data:
        print(
            f"\t{port.device}:\n\t  Description: {port.description}\n\t  Serial Number: {port.serial_number}\n\t  Manufacturer: {port.manufacturer}"
        )

    print("\n")

    # print(COMPorts.get_device_by_description(description="Arduino Leonardo"))
    # print(COMPorts.get_description_by_device(device="COM3"))
