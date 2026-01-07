import asyncio
from collections.abc import Coroutine
from typing import Union, Dict
from loguru import logger


class TaskManager:
    """Class used to track references of scheduled tasks. Tasks are scheduled by providing a key and coro to schedule_task(),
    and can be cancelled using cancel_task().

    **Only infinite loop tasks should be scheduled this way.
    """

    def __init__(self, name: str):
        self._name = name
        self._tasks: Dict[str, asyncio.Task] = {}
        self._garbage_collector_ref: asyncio.Task

    async def a_init(self):
        logger.debug(f"Async init for task_manager: {self._name}")
        self._garbage_collector_ref = asyncio.create_task(self._garbage_collector())

    async def _register_task(self, key: str, task: asyncio.Task):
        self._tasks[key] = task

    async def schedule_task(self, key: str, coro: Coroutine):
        task = asyncio.create_task(coro=coro, name=key)
        await self._register_task(key=key, task=task)

    async def cancel_task(self, key):
        task = self._tasks[key]
        task.cancel()
        self._tasks.pop(key)

    async def cancel_all_tasks(self):
        for key in self._tasks.keys():
            await self.cancel_task(key=key)

        self._tasks.clear()

    async def list_tasks(self):
        task_list = list(self._tasks.keys())
        logger.debug(f"Task list: {task_list}")
        return task_list

    async def _garbage_collector(self):
        logger.debug(f"Starting garbage_collector for task_manager: {self._name}")
        while True:
            delete_task = []
            for key in self._tasks.keys():
                task = self._tasks[key]

                if task.done():

                    err = task.exception()

                    if isinstance(err, BaseException):
                        logger.error(
                            f"Exception thrown from TaskManger: {self._name}, and key: {key}"
                        )
                        logger.exception(err)

                    delete_task.append(key)

            for key in delete_task:
                self._tasks.pop(key)

            await asyncio.sleep(1)


if __name__ == "__main__":
    import time

    # Testing garbage collector:
    async def timer(n: int):
        while True:
            await asyncio.sleep(n)
            print(f"Time: {time.time()}")

    async def error():
        await asyncio.sleep(10)
        raise ValueError

    async def list_tasks(tm: TaskManager):
        while True:
            print(f"Tasks: {list(tm._tasks.keys())}")
            await asyncio.sleep(1)

    async def main():
        tm = TaskManager()

        await tm.schedule_task(key="timer", coro=timer(n=1))
        await tm.schedule_task(key="list_tasks", coro=list_tasks(tm=tm))
        await tm.schedule_task(key="error", coro=error())

    loop = asyncio.get_event_loop()
    asyncio.ensure_future(main())
    loop.run_forever()
