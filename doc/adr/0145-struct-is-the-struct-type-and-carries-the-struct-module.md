# 145. Struct is the struct type and carries the struct module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program cannot read or write a binary record: a file header, a network packet, the fields of a format another program wrote. `bytes` and `int.from_bytes` read one number at a time, and `import struct` is refused (ADR 9).

The project owner asked for `struct` under the rules set for `Math` (ADR 94) and for attributes (ADR 115): the module's constants and Python's attributes are attributes, except where `object` already answers the name, and a message lives on a POOP type only when Python has a method of that type behind it. No builtin type has a `pack` or an `unpack`, so the functions cannot be messages of `bytes` or `int`.

`struct.__all__` holds six functions, the `Struct` class and the `error` exception. The functions and the methods of a compiled `Struct` share five names, `pack`, `unpack`, `pack_into`, `unpack_from` and `iter_unpack`, and differ only in where the format comes from: `struct.pack(">I", 1)` and `struct.Struct(">I").pack(1)` answer the same bytes.

ADR 97 weighed the same shape for `decimal`, a module whose name is its main type's, and chose one name that is the type and holds the module on its class side. Here the shared names make that one name answer `pack` on both sides, with a different first argument on each.

## Decision

`Struct` is injected into every program beside the other mirrored names. It is Python's `struct.Struct`, and its class side is the `struct` module.

- `Struct(format)` compiles a format given as a `str` or a `bytes`. An instance answers `pack`, `unpack`, `pack_into`, `unpack_from` and `iter_unpack` with `Struct`'s parameters, and has `size` as a read-only attribute, as in Python. `format` stays `object`'s message, the `format()` builtin, as ADR 115 keeps `object`'s messages on every receiver and `memoryview`'s `format` with them; the format reads in the value's print, `Struct('>IH')`.
- The class answers `calcsize`, `pack`, `unpack`, `pack_into`, `unpack_from` and `iter_unpack` with the module's parameters, the format first. They are `class_side` messages of a metaclass of `Struct`'s own, as an enum's class-side messages live on `EnumType`, so `Struct.pack` reads the module's function and `Struct(">I").pack` the instance's method.
- `Struct.error` is a mirror of `struct.error` under `Exception`, reached through the class as `Re.PatternError` is, and is what a bad format, a buffer of the wrong size or a value out of range raises, with `struct`'s own sentence.
- Bytes out are a POOP `bytes`; `unpack` answers a `tuple` of POOP values (`int`, `float`, `bool`, `bytes`), and `iter_unpack` a one-shot iterator of them, `unpack_iterator`, which answers every collection message. A buffer read is a `bytes`, a `bytearray` or a `memoryview`; a buffer written by `pack_into` is a `bytearray` or a writable `memoryview`, changed in place.

Refusals follow ADR 38: a wrong kind in POOP's words (`#Struct expects a format as a str or a bytes, got an int`, `#unpack expects a buffer of bytes, got a str`, `#pack_into writes into a bytearray or a writable memoryview, got a bytes`), since CPython's sentences name a call and an argument position (`Struct() argument 1 must be a str or bytes object, not int`) or nothing at all (`a bytes-like object is required, not 'str'`).

## Consequences

- `import struct` is answered with `import is forbidden — struct is already in scope as Struct, as in Struct.pack(">I", 1)`. The general sentence lists `Struct` among the injected names.
- A program's own class named `Struct` is refused as a shadow of an injected name.
- `Struct` answers messages on its class side that Python's `Struct` class does not, as `Decimal` does.
- `Struct(">I").format` is the `format()` builtin, not Python's attribute. A program that needs the format as a `str` keeps the one it compiled.
- A function a later Python adds to `struct.__all__`, or a member it adds to `struct.Struct`, fails `tests/test_types/test_struct.py` until POOP answers it.
