import serial.tools.list_ports
import asyncio
from collections.abc import Coroutine

# import serial_asyncio
import time

import sys
from typing import Optional, Union


class CDataPoint:
    def __init__(
        self, data: Optional[Union[str, int, float]] = None, t: Optional[float] = None
    ) -> None:
        if t is None:
            self.time = time.time()
        else:
            self.time = t

        self.data = data

    def __repr__(self) -> str:
        return f"time: {self.time} \tdata: {self.data}"


class PortObject:
    """
    Used to help create list
    """

    def __init__(
        self,
        device: str = None,
        description: str = None,
        serial_number: str = None,
        manufacturer: str = None,
    ) -> None:
        self.device = device
        self.description = description
        self.serial_number = serial_number
        self.manufacturer = manufacturer

    def __repr__(self) -> str:
        rep = f"  \nDevice: {self.device}\n  Description: {self.description}\n  Serial_Number: {self.serial_number}\n  Manufacturer: {self.manufacturer}\n"
        return rep


class PortRouter:
    """
    Abstract PortRouter class that selects the correct serial port using the device serial_number.

    Instantiating the class should be done in a try,catch to check if serial_number is not unique.

    **Note - does not work for Bluetooth COM ports as they DO NOT HAVE A SERIAL NUMBER!
    """

    def __init__(
        self,
        serial_number: str = None,
        port: str = None,
        baudrate: int = 9600,
        testFlag: bool = False,
    ) -> None:

        # Private properties:
        self._serial_number = None
        self._manufacturer = None
        self._testFlag = None
        self._port = None
        self._description = None
        self._baudrate = None

        # Checking whether unique port is avaible based off of provided port and serial number
        check_serial_number = None
        check_port = None
        serial_portObject = None
        port_portObject = None

        if isinstance(serial_number, str):
            self.serial_number = serial_number
            check_serial_number, serial_portObject = self.searchByField(
                self.serial_number
            )

        if isinstance(port, str):
            self.port = port
            check_port, port_portObject = self.searchByField(self.port)

        self.testFlag = testFlag
        self.baudrate = baudrate

        if check_serial_number:
            print(f'Selecting PortRouter using serial number: "{self.serial_number}"')
            self.port = serial_portObject.device
            self.serial_number = serial_portObject.serial_number
            self.manufacturer = serial_portObject.manufacturer
            self.description = serial_portObject.description
        elif check_port:
            print(f'Selecting PortRouter using port: "{self.port}"')
            self.port = port_portObject.device
            if isinstance(port_portObject.manufacturer, str):
                self.manufacturer = port_portObject.manufacturer
            if isinstance(port_portObject.description, str):
                self.description = port_portObject.description
        else:
            raise Exception(
                f'No devices found using:\n\tport: "{self.port}"\n\tserial number: "{self.serial_number}"'
            )

    def __repr__(self) -> str:
        rep = f"Device: {self.port}\n\tDescription: {self.description}\n\tSerial_Number: {self.serial_number}\n\tManufacturer: {self.manufacturer}\n\tTestFlag: {self.testFlag}"
        return rep

    def searchByField(self, field: str) -> tuple[bool, PortObject]:
        # regex expression to pass to .grep to search for field
        field = "(?i)" + field  # forces case insensitive
        deviceList_iter = serial.tools.list_ports.grep(field)

        # Extract all results from deviceList_iter (generator, not list) and store in list so it is easier to work with
        deviceList = []
        for device in deviceList_iter:
            obj = PortObject(
                device=device.device,
                description=device.description,
                serial_number=device.serial_number,
                manufacturer=device.manufacturer,
            )

            deviceList.append(obj)

        if len(deviceList) == 1:
            return True, deviceList[0]
        elif len(deviceList) > 1:
            print(f'Field: "{field}" is not unique!')
            return False, PortObject()
        else:
            print(f'Field: "{field}" has 0 returns.')
            return False, PortObject()

    """Getters and setters for private properties"""

    @property
    def port(self):
        return self._port

    @port.setter
    def port(self, new_port):
        if isinstance(new_port, str):
            self._port = new_port
        else:
            raise TypeError(
                f'Provided port: "{str(new_port)}" is inappropriate argument type: {str(type(new_port))}, must be type str!'
            )

    @property
    def serial_number(self):
        return self._serial_number

    @serial_number.setter
    def serial_number(self, new_serial_number):
        if isinstance(new_serial_number, str):
            self._serial_number = new_serial_number
        else:
            raise TypeError(
                f'Provided serial_number: "{str(new_serial_number)}" is inappropriate argument type: {str(type(new_serial_number))}, must be type str!'
            )

    @property
    def manufacturer(self) -> str:
        return self._manufacturer

    @manufacturer.setter
    def manufacturer(self, new_manufacturer):
        if isinstance(new_manufacturer, str):
            self._manufacturer = new_manufacturer
        else:
            raise TypeError(
                f'Provided manufacturer: "{str(new_manufacturer)}" is inappropriate argument type: {str(type(new_manufacturer))}, must be type str!'
            )

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, new_description):
        if isinstance(new_description, str):
            self._description = new_description
        else:
            raise TypeError(
                f'Provided description: "{str(new_description)}" is inappropriate argument type: {str(type(new_description))}, must be type str!'
            )

    @property
    def baudrate(self) -> str:
        return self._baudrate

    @baudrate.setter
    def baudrate(self, new_baudrate):
        if isinstance(new_baudrate, int):
            self._baudrate = new_baudrate
        else:
            raise TypeError(
                f'Provided baudrate: "{str(new_baudrate)}" is inappropriate argument type: {str(type(new_baudrate))}, must be type int!'
            )

    @property
    def testFlag(self) -> bool:
        return self._testFlag

    @testFlag.setter
    def testFlag(self, new_testFlag: str):
        if isinstance(new_testFlag, bool):
            self._testFlag = new_testFlag
        else:
            raise TypeError(
                f'Provided testFlag value: "{str(new_testFlag)}" is inappropriate argument type: {str(type(new_testFlag))}, must be type bool!'
            )

    """Can be called using PortRouter class, not instance [ex: PortRouter.listPorts()]"""

    @staticmethod
    def listPorts():
        deviceList = serial.tools.list_ports.comports()
        for port in deviceList:
            if port.device != None:
                print(
                    f"\t{port.device}:\n\t  Description: {port.description}\n\t  Serial Number: {port.serial_number}\n\t  Manufacturer: {port.manufacturer}"
                )


""" class AIOSerial - not used
class AIOSerial:
    '''
    Asynchronous serial I/O using asyncio Serial Streams. Must await/schedule async_init to be able to use!
    '''

    def __init__(self, portRouter: PortRouter, terminator: str = '\r') -> None:
        self.reader = None
        self.writer = None
        self.portRouter = portRouter
        self.terminator = terminator
        self.testFlag = portRouter.testFlag

        self._send_queue = asyncio.Queue()
        self._recv_queue = asyncio.Queue()

    async def init(self):
        '''
        Must be called in the thread where AIOSerial member methods are called!
        '''
        self.reader, self.writer = await serial_asyncio.open_serial_connection(url= self.portRouter.port, baudrate = self.portRouter.baudrate)
        print(f'Reader and writer created:\n\treader = {self.reader}\n\twriter = {self.writer}')

    async def recv_init(self):
        ''' 
        Long running task, use through hardware service schedule long task 
        '''
        while True:
            byte_msg = await self.reader.readuntil(self.terminator.encode())
            msg = byte_msg.decode()
            if msg:
                # print(f'Received message from {self.portRouter.port} and added to internal queue: "{msg[0:-1]}"')
                data = CDataPoint(msg)
                self._recv_queue.put_nowait(data)
    
    async def send(self, msg: str):
        '''
        Can be called in main or child threads. Adds message to self._send_queue() to be sent. 
        '''
        try:
            self._send_queue.put_nowait(msg)
            # print(self._send_queue)
        except Exception as err:
            print(err)
            print("The AIOSerial _send_queue is full!")

    async def send_init(self):

        while True:
            if (self._send_queue.empty()):
                await asyncio.sleep(0)
                
            else:
                # print("In send task")
                msg = await self._send_queue.get()
                msg = msg + self.terminator
                byte_msg = msg.encode()
                try:
                    self.writer.write(byte_msg)
                    await self.writer.drain()
                    self._send_queue.task_done()
                    # print(f'Send message from {self.portRouter.port}: "{msg!r}"')
                except Exception as err:
                    print(err)
                    
                    
    async def get_recv_queue(self) -> Union[None, CDataPoint]:
        if self._recv_queue.empty():
            return None
        else:
            try:
                return self._recv_queue.get_nowait()
            
            except Exception as err:
                print(err)

    async def close(self):
        self.writer.close()
        await self.writer.wait_closed()
"""


class HardwareService:
    """
    Template for all hardware_services.
    """

    def __init__(self):
        self._long_tasks = {}

    async def add_long_task(self, key: str, task: asyncio.Future):
        self._long_tasks[key] = task
        print(f"Adding task for: {key}")

    async def schedule_long_task(self, key: str, coro: Coroutine):
        task = asyncio.create_task(coro)
        await self.add_long_task(key, task)

    async def cancel_long_task(self, key: str):
        """
        Schedules task to be cancelled and removes Future from self._task_list
        """
        future = self._long_tasks[key]
        future.cancel()
        print(f"Cancelling task for: {key}")
        self._long_tasks.pop(key)

    async def cancel_all_long_tasks(self):
        """
        Iterate through and cancel all long task (Futures) AND THEN empty self._long_tasks dict of all cancelled futures
        """
        keyList = (
            self._long_tasks.keys()
        )  # Using keyList so not changing dict size on each iteration!
        for key in keyList:
            future = self._long_tasks[key]
            future.cancel()
            print(f"Cancelling task for: {key}")

        self._long_tasks.clear()

    async def async_init(self):
        """Overwrite this function when inheriting class"""
        pass

    @staticmethod
    async def cancel_future(future: asyncio.Future):
        """
        Used to cancel futures in threads
        """
        future.cancel()


# async def test(aios: AIOSerial):
#     await aios.async_init()
#     await aios.send('Hello World!')
#     await aios.send('I hope this works!')
#     # asyncio.create_task(aios.recv_init())
#     while True:
#         await aios.send("hi")
#         await asyncio.sleep(1)


if __name__ == "__main__":
    r = PortRouter(port="COM1", baudrate=115200, testFlag=False)
    # s = AIOSerial(portRouter= r, terminator= '\r')
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    # asyncio.ensure_future(test(s))
    loop.run_forever()


# FUNCTIONING PROTOCOL EXAMPLE BELOW:
"""
class Output(asyncio.Protocol):

        # def __init__(self):
        #     super().__init__()
        #     self._transport = None

        def connection_made(self, transport):
            self._transport = transport
            print('port opened', self._transport)
            self._transport.serial.rts = False
            self._transport.write(b'Hello, World!\n')

        def data_received(self, data):
            print('data received', repr(data))
            if b'\n' in data:
                self._transport.close()

        def connection_lost(self, exc):
            print('port closed')
            self._transport.loop.stop()

        def pause_writing(self):
            print('pause writing')
            print(self._transport.get_write_buffer_size())

        def resume_writing(self):
            print(self._transport.get_write_buffer_size())
            print('resume writing')

    loop = asyncio.get_event_loop()
    coro = serial_asyncio.create_serial_connection(loop, Output, 'COM1', baudrate=9600)
    transport, protocol = loop.run_until_complete(coro)
    loop.run_forever()
    loop.close()
"""
