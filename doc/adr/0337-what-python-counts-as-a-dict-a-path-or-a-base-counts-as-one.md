# 337. What Python counts as a dict, a path or a base counts as one

Date: 2026-12-26

## Status

Accepted

Amends [140. Http is an injected class holding client and cookies](0140-http-is-an-injected-class-holding-client-and-cookies.md)

Amends [169. Shelve is an injected class mirroring part of the shelve module](0169-shelve-is-an-injected-class-mirroring-part-of-the-shelve-module.md)

Amends [248. Os mirrors the rest of Python's os through one bridge](0248-os-mirrors-the-rest-of-python-s-os-through-one-bridge.md)

Amends [250. A manager holds POOP values in a forked server](0250-a-manager-holds-poop-values-in-a-forked-server.md)

## Context

A comparison of each mirror with its Python class found places where Python takes a value for what it answers and POOP looked at its class:

- A jar of cookies and a `Morsel` are `dict`s in Python and a `Shelf` is a mapping. In POOP none compared with a `dict`, a jar was not equal to another with the same cookies, and an empty one was true.
- `Path`, `Os.path` and the rest take anything with an `__fspath__`. POOP took a `str` or a `Path`, and refused the `DirEntry`s that `Os.scandir` answers.
- `IPv4Interface` is an `IPv4Address`, `UDPServer` a `TCPServer`, `excel_tab` an `excel` and each help formatter a `HelpFormatter`. `is_instance` and `is_subclass` answered `False`.
- `Os.name` answered the block of the message `name()` every class answers, where Python's is `"posix"`.

## Decision

- `Http.cookies.SimpleCookie`, `BaseCookie`, `Morsel` and `Shelve.Shelf` are walked, counted, tested for truth and compared as the mappings they are. A jar and a morsel take `|` and answer `True` to `is_instance(dict)`. A `dict` compared with one asks it back.
- Every function that takes a path takes a `DirEntry` and an object of a program's class that defines `__fspath__`.
- A mirror extends the mirror of its Python base where that adds nothing false. Where it would, as with a jar that holds no POOP `dict`, `is_instance`, `is_subclass` and `Unittest`'s asserts count it as one.
- `Os.name` answers a `str`, `"posix"` or `"nt"`, which called with nothing answers `"Os"`, as every class does.
- A proxy of a managed `list`, `dict` or `set` takes the operators Python's takes, and `dict(proxy)` answers a `dict`. `Manager().set()` answers a `SetProxy`.

An exception mirror still has one parent (ADR 140): `RemoteDisconnected` is not an `OSError`, nor `Io.UnsupportedOperation` a `ValueError`. `Http.client.HTTPMessage` is not an `Email.message.Message`, whose messages it does not all answer, and a `CodecInfo` is not a `tuple`.

## Consequences

- `if_true` and `bool` on an empty jar, `Shelf` or `EmailMessage` now see it as empty.
- A jar, a `Shelf`, a `Context` and the two values of `Xmlrpc.client` can no longer be a key or a set's element, as in Python.
