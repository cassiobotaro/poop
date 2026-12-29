import asyncio
from typing import TYPE_CHECKING, Self, cast, final

from poop.types._hooked import begun, crossing, past
from poop.types.async_future import new_task, wrap
from poop.types.error import Error
from poop.types.none import none
from poop.types.object import Object

if TYPE_CHECKING:
    from poop.types.async_future import Task
    from poop.types.none import NoneClass


# What a group cancelled before it is entered asks itself as it is.
_HOOKS = {"cancel": crossing("cancel")}


@final
class TaskGroup(Object, name="TaskGroup"):
    """What `Async.TaskGroup()` builds: tasks that end together (ADR 270).

    Wraps `asyncio.TaskGroup`, entered with `AsyncWith`: the body is handed
    the group, `create_task` starts a task in it, and leaving waits for every
    task. A task that fails cancels the others, and the failures are raised
    together as an `ExceptionGroup`, which `Try.except_star` takes apart.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: asyncio.TaskGroup

    def __init__(self) -> None:
        begun(self, asyncio.TaskGroup, _HOOKS)()

    def create_task(
        self, coro: object, *, name: object = none, eager_start: object = none
    ) -> Task:
        return cast(
            "Task",
            wrap(
                new_task(
                    coro, "create_task", name, eager_start, self._native.create_task
                )
            ),
        )

    def cancel(self) -> NoneClass:
        """Ends the group: its tasks and its body are cancelled, and it leaves."""
        past(self._native).cancel()
        return none

    def __str__(self) -> str:
        return "<TaskGroup>"

    async def __aenter__(self) -> Self:
        await self._native.__aenter__()
        return self

    async def __aexit__(self, kind: object, error: object, traceback: object) -> bool:
        # As `Timeout`'s: `asyncio` needs the native exception back, to tell
        # a cancellation of its own from the body's failure.
        exception = error._exception if isinstance(error, Error) else None
        # True once a group sent `cancel` has ended, so nothing is raised.
        leaves = await self._native.__aexit__(
            type(exception) if exception is not None else None,
            exception,
            exception.__traceback__ if exception is not None else None,
        )
        return bool(leaves)
