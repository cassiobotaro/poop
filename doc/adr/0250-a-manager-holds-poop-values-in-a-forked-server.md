# 250. A manager holds POOP values in a forked server

Date: 2026-12-13

## Status

Accepted

Amends [229. Multiprocessing runs a block in a forked process](0229-multiprocessing-runs-a-block-in-a-forked-process.md)

Amended by [333. A field or an argument is the program's under any name](0333-a-field-or-an-argument-is-the-program-s-under-any-name.md)

Amended by [337. What Python counts as a dict, a path or a base counts as one](0337-what-python-counts-as-a-dict-a-path-or-a-base-counts-as-one.md)

Amended by [340. An argument takes every kind Python takes](0340-an-argument-takes-every-kind-python-takes.md)

## Context

ADR 229 left `multiprocessing.Manager` out, because Python's manager sends every value to its server, and every answer back, with CPython's own pickler, which refuses a POOP value. A program that shares a list, a dict or a counter between processes through a manager had no POOP form.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

- `Multiprocessing.Manager()` and a context's `Manager()` answer a started `SyncManager`, as Python's do. Its server is Python's own manager server, forked, with a thread for each connection and a connection for each thread of each process.
- The server holds POOP values: `list` and `dict` build a POOP `List` and `Dict`, `Namespace` a set of fields, `Value` a value and its typecode, `Array` an `Array`, and `Lock`, `RLock`, `Semaphore`, `BoundedSemaphore`, `Condition`, `Event`, `Barrier`, `Queue` and `JoinableQueue` the POOP `Threading` and `Queue` objects.
- Each message a proxy is sent goes to the server with its arguments written by `Pickle`, and its answer comes back the same way. A message that answers the held value itself answers the proxy, and a view or an iterator comes back as a `list`, as Python's `DictProxy.keys()` answers. An error the server raises is raised again in the program with its class.
- A message that takes a block runs on a copy of the value, as Python's `for x in proxy` reads the value through the proxy. A message that would change the value that way is refused with `Pickle.PicklingError`, as Python refuses a function it cannot pickle.
- The proxies are named as Python's are: `ListProxy`, `DictProxy`, `NamespaceProxy`, `ValueProxy`, `ArrayProxy`, `AcquirerProxy`, `ConditionProxy`, `EventProxy`, `BarrierProxy` and `AutoProxy`. A namespace's fields are read and written as attributes. A lock's proxy is entered and left by `With`. `Condition.wait_for` runs its block in the program, as Python's `ConditionProxy.wait_for` does.
- A proxy may be handed to a manager to build a value on, as in `manager.Condition(manager.Lock())`.
- A "spawn" or "forkserver" context is refused when the manager is built, as ADR 229 refuses such a process.

## Consequences

- A proxy stored inside a managed value is refused, where Python stores it and answers a proxy when it is read.
- `BaseManager`, `register` and the manager's `Pool` are not mirrored.
- Printing a managed list or dict prints it as a POOP `List` or `Dict` prints.
