# 229. Multiprocessing runs a block in a forked process

Date: 2026-12-12

## Status

Accepted

Amends [205. numbers, threading, inspect, wsgiref and turtle stay out](0205-numbers-threading-inspect-wsgiref-and-turtle-stay-out.md)

Amended by [234. A process forks unless the program chooses another method](0234-a-process-forks-unless-the-program-chooses-another-method.md)

Amended by [249. A pool forks its workers for each call](0249-a-pool-forks-its-workers-for-each-call.md)

Amended by [245. The thread and descriptor reasons no longer hold](0245-the-thread-and-descriptor-reasons-no-longer-hold.md)

Amended by [250. A manager holds POOP values in a forked server](0250-a-manager-holds-poop-values-in-a-forked-server.md)

Amended by [251. Shared ctypes hold C values the processes share](0251-shared-ctypes-hold-c-values-the-processes-share.md)

Amended by [355. A descriptor goes where Python takes one](0355-a-descriptor-goes-where-python-takes-one.md)

## Context

ADR 205 left `multiprocessing` out of POOP with `threading` and `signal`, because "POOP runs one program on one thread". On 2026-12-12 the project owner set a new rule: POOP behaves like Python, with stronger object-oriented elements, and the only legitimate restrictions are on introspection and the interpreter's internals, and asked for every restriction beyond those to be removed. ADRs 227 and 228 brought threads and signals in.

Python starts a child process in one of three ways. A "fork" child is a copy of the parent, made by the system, so it already holds the target and every object the target reaches. A "spawn" child is a fresh interpreter, and a "forkserver" child is forked from a server process that never ran the program; both are sent the process object, target included, pickled. Python 3.14 made "forkserver" the default on Linux, and "spawn" is the default on macOS and Windows.

A POOP block is a Python function the program's source compiled to, closing over the program's namespace. `pickle` writes a function by its module and name, and a block has neither in any module a fresh interpreter could import: the program is not a module, and a lambda has no name. Pickling one fails in CPython, `Can't pickle local object`. The same holds for a program's own subclass of `Process`, whose class lives in the program's namespace. So under "spawn" and "forkserver" no block can be a child's target. That is a limit of the host, not a POOP rule, and no change to POOP lifts it short of making every block importable by a child, which would mean exposing the program as a module.

Values cross between processes in Python through `Queue`, `Pipe` and a `Manager`, all of which pickle them with CPython's own pickler. CPython's pickler refuses POOP values, which are subclasses that only look like Python's builtins (`Can't pickle <class 'list'>: it's not the same object as builtins.list`). `Pickle` (ADR 168) writes a POOP value as its Python twin would be written and reads it back as a POOP value.

## Decision

`Multiprocessing` is injected into every program beside the other injected classes. It has no instances, and it holds, under Python's names and with Python's parameters:

- `Process(group=None, target=None, name=None, args=(), kwargs=None, *, daemon=None)`, which runs `target`, a block, with `args` and `kwargs` in a child process, and answers `start`, `run`, `join`, `is_alive`, `terminate`, `kill` and `close`, and `name`, `daemon`, `pid`, `ident`, `exitcode` and `authkey`. A program's subclass overrides `run`, as in Python.
- `get_context(method=None)`, `get_start_method`, `set_start_method` and `get_all_start_methods`. A context is a `ForkContext`, `SpawnContext` or `ForkServerContext`, and holds its own `Process` class, `ForkProcess` and the others, and the module's functions, as Python's contexts do.
- `Queue`, `JoinableQueue`, `SimpleQueue` and `Pipe`, whose values are written and read as `Pickle.dumps` and `Pickle.loads` write and read them, so a child sends back the POOP values it was handed, lists, dicts, tuples, numbers, strings and the program's own classes alike.
- `Lock`, `RLock`, `Semaphore`, `BoundedSemaphore`, `Condition`, `Event` and `Barrier`, Python's own, shared by the processes of the program and entered with `With` where Python enters them with `with`.
- `current_process`, `parent_process`, `active_children`, `cpu_count` and `freeze_support`, and the exceptions `ProcessError`, `BufferTooShort`, `TimeoutError` and `AuthenticationError`, module mirrors under `Exception`.

The start method is Python's: the default stays the platform's, and `Multiprocessing.Process` reads it when the process starts, as Python's does. A block runs in a "fork" process, from `Multiprocessing.get_context("fork")` or after `Multiprocessing.set_start_method("fork")`. Starting a "spawn" or "forkserver" process raises `Pickle.PicklingError` with `a 'spawn' process is sent its target pickled, and a block does not pickle — a block runs in a 'fork' process, from Multiprocessing.get_context('fork')`, where Python raises a `PicklingError` too. No child is started.

An error a child's `run` raises is printed on the child's standard error as `Process <name>:` and the uncaught report's traceback (ADR 93), and the child ends with status 1, as Python's child does. A refusal Python raises is raised as its mirror with Python's sentence, but for the two that name the native: a closed queue is `Queue is closed`, and a `task_done` too many is `Queue.Queue`'s sentence.

Left out, each for a stated reason:

- `Pool` and `Manager`. A pool sends each task's function to a worker through CPython's pickler, whatever the start method, so a block never reaches a worker: a limit of the host, as above. A manager's proxies pickle every value and every method call with CPython's pickler, which refuses POOP values.
- `Value`, `Array`, `RawValue` and `RawArray`. They take a ctypes type or a type code and share C memory. They are not refused by the host; mirroring them is a decision of its own, left for a later ADR.
- `get_logger` and `log_to_stderr`, which hand out `logging`'s native logger, and `reducer`, `allow_connection_pickling`, `set_executable` and `set_forkserver_preload`, which configure the pickling and the interpreter a "spawn" or "forkserver" child starts with.
- A connection's `fileno` and `recv_bytes_into`, and a process's `sentinel`, which hand out a file descriptor or fill a buffer in place; a POOP program holds no descriptor (ADRs 195 and 204).

## Consequences

- `import multiprocessing` is answered with `import is forbidden — multiprocessing is already in scope as Multiprocessing, as in Multiprocessing.get_context("fork").Process(target=lambda: "hi".print()).start()`. The general sentence lists `Multiprocessing`.
- A program that uses processes chooses "fork" explicitly. Python 3.14 warns that forking a process that runs threads can deadlock the child; that holds for POOP too, as it is Python's fork.
- Values cross processes only as `Pickle` can write them: a value `Pickle` refuses, a block or an open file, cannot be put on a queue, as in Python.
- Windows has no "fork", so a POOP program there cannot run a block in another process.
- `tests/test_types/test_multiprocessing.py` holds `Multiprocessing` to `multiprocessing.__all__` minus the names left out, and runs every test in "fork" children joined before the test ends.
