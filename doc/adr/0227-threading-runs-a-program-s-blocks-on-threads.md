# 227. Threading runs a program's blocks on threads

Date: 2026-12-12

## Status

Accepted

Amends [205. numbers, threading, inspect, wsgiref and turtle stay out](0205-numbers-threading-inspect-wsgiref-and-turtle-stay-out.md)

## Context

ADR 205 left `threading`, with `multiprocessing` and `signal`, out of POOP because "POOP runs one program on one thread". On 2026-12-12 the project owner set a new rule: POOP behaves like Python, with stronger object-oriented elements, and the only legitimate restrictions are on introspection and the interpreter's internals, and asked for every restriction beyond those to be removed. Running work beside the program is neither introspection nor an internal of the interpreter, so the premise of one thread is one of those restrictions.

Nothing in POOP stops a block from running on another thread. A block is a Python function over the program's namespace, the interpreter keeps no state per thread (ADR 128), and every POOP value is a Python object. What a mirror has to do is what every mirror does: hand the program POOP values, never the natives underneath, and word Python's refusals in POOP's words.

`threading.__all__` holds thirty-one names in Python 3.15. Six of them, `settrace`, `setprofile`, `gettrace`, `getprofile`, `settrace_all_threads` and `setprofile_all_threads`, install or read hooks that the interpreter calls with its frames, which POOP keeps out of reach (ADR 190).

## Decision

`Threading` is injected into every program beside the other injected classes. It has no instances, and it holds every name of `threading.__all__` but the six hooks, under Python's names and with Python's parameters:

- `Thread(group=None, target=None, name=None, args=(), kwargs=None, *, daemon=None, context=None)` runs `target`, a block, with `args` and `kwargs`, the POOP values the program gave, on a native thread. It answers `start`, `run`, `join(timeout=None)` and `is_alive`, and `name`, `daemon`, `ident` and `native_id` as attributes; `name` and `daemon` can be assigned. A program's subclass overrides `run`, as in Python, and its initializer must send the one it inherits. `context` is a `Contextvars.Context`.
- `Timer(interval, function, args=None, kwargs=None)` is a `Thread` that calls its block once after `interval` seconds unless `cancel` is sent first.
- `Lock`, `RLock`, `Condition`, `Semaphore`, `BoundedSemaphore`, `Event` and `Barrier` wrap Python's own and answer its methods. A lock, the condition and the semaphores are entered with `With`, as Python enters them with `with`: entering acquires and answers `True`, leaving releases. `Condition.wait_for` takes a block. `Barrier`'s `action` is a block.
- `local` is Python's own `threading.local` under the POOP root, so each thread sees its own attributes, and a subclass's initializer runs again in each thread that reads it.
- `current_thread`, `main_thread`, `enumerate`, `active_count`, `get_ident`, `get_native_id` and `stack_size` are messages of the class. A thread POOP did not start, the main thread among them, is answered as a `Thread` too.
- `serialize_iterator`, `synchronized_iterator` and `concurrent_tee`, new in Python 3.15, answer POOP iterators.
- `TIMEOUT_MAX` is a `float`. `ThreadError` is `RuntimeError`, as in Python, and `BrokenBarrierError` is a module mirror under `RuntimeError`.

A refusal Python raises is raised as its mirror with Python's sentence, which names no call: `release unlocked lock`, `cannot join current thread`, `Semaphore released too many times`. A timeout too large for the clock is `timeout is longer than Threading.TIMEOUT_MAX seconds`, where CPython names its C type. `blocking` and `daemon` are a `bool`, and none reads as false, as in Python.

An error a thread's `run` raises reaches `Threading.excepthook` with an `ExceptHookArgs` of POOP values: `exc_type` is the class a `Try` handler matches, `exc_value` the `Error` it is given, `exc_traceback` none, as `With` hands an exit, and `thread` the `Thread`. The default hook prints `Exception in thread <name>:` and the traceback the uncaught report prints (ADR 93) on standard error. A program assigns its own block, `Threading.excepthook = lambda args: …`, as it assigns `threading.excepthook` in Python; it is the one name of a builtin class a program can assign, and none puts the default back. `SystemExit` ends a thread in silence.

A program ends when its last thread that is not a daemon ends, as Python's interpreter waits for those threads before it exits. The executor waits for them when the program's own code is done, inside the program's recursion limit, so a thread recurses as deep as the program. The REPL's prompt comes back at once, as Python's does.

A thread's default name is `threading`'s, `Thread-1` and on. Python appends the target's function name; a block has none, so POOP appends nothing.

## Consequences

- `import threading` is answered with `import is forbidden — threading is already in scope as Threading, as in Threading.Thread(target=lambda: "hi".print()).start()`. The general sentence lists `Threading`.
- A program's own class named `Threading` is refused as a shadow of an injected name.
- POOP's values are as safe to share between threads as the Python objects they wrap: a program that changes a list from two threads guards it with a lock, as in Python.
- ADR 205's other reasons stand: `numbers`, `inspect`, `ast`, `typing`, `abc`, `weakref`, `wsgiref` and `turtle` stay out.
- `tests/test_types/test_threading.py` holds `Threading` to `threading.__all__` minus the six hooks.
