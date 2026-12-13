# 334. Shared ctypes hold C values the processes share

Date: 2026-12-13

## Status

Accepted

Amends [312. Multiprocessing runs a block in a forked process](0312-multiprocessing-runs-a-block-in-a-forked-process.md)

## Context

ADR 312 left `multiprocessing.Value`, `Array`, `RawValue` and `RawArray` out, because they take `ctypes` types, which POOP does not mirror. Each also takes a typecode, a `str` such as `"i"` or `"d"`, which is how most programs build them. A counter that worker processes add to, the common use, had no POOP form.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

- `Multiprocessing.Value(typecode, *args, lock=True)`, `Array(typecode, size_or_initializer, lock=True)`, `RawValue(typecode, *args)` and `RawArray(typecode, size_or_initializer)`, and a context's four, build Python's shared values, in memory a fork shares with its children.
- A typecode is a `str`; a `ctypes` type has no POOP form to pass instead.
- `Value` answers a `Synchronized` with `value`, `get_lock`, `get_obj`, `acquire` and `release`, entered by `With`. `Array` answers a `SynchronizedArray`, or a `SynchronizedString` for `"c"`, with `at`, `at_put` and `len` for the items, and `value` and `raw` for the text. `lock=False` answers the raw value, and a lock from `Multiprocessing.Lock()` or `RLock()` guards it.
- A raw value and a raw array are named for their C type, as Python names them: `c_int`, `c_double_Array_4`. A `"c"` array answers `value` and `raw`, and a `"u"` array `value`.
- An item is read and written as a POOP value, and one the C type cannot hold is refused as `a c_int holds an int, got a str`.

## Consequences

- Subscripting stays POOP's `at` and `at_put`, so `a[0] = 1` is `a.at_put(0, 1)`.
- A `ctypes` type, a structure or a pointer cannot be shared, since POOP has no `ctypes`.
