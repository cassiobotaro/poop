# 146. Array is the array type and carries the array module

Date: 2026-12-08

## Status

Accepted

Amended by [289. A refusal spells none, a file opened as text or bytes, and a list of strs](0289-a-refusal-spells-none-a-file-opened-as-text-or-bytes-and-a-list-of-strs.md)

## Context

A POOP program has no compact sequence of machine numbers: a `list` holds an object for every element, and a program that reads samples, pixels or the fields of a binary file has no way to say "these are all 16-bit integers" or to turn them into bytes and back. `import array` is refused (ADR 9).

The project owner asked for `array` under the rules set for `Math` (ADR 94) and for attributes (ADR 115): the module's constants and Python's attributes are attributes, and a message lives on a POOP type only when Python has a method of that type behind it. They asked that `array.array` be a POOP type with Python's methods that works with POOP's collection messages, and that bytes in and out be POOP's `bytes`.

Python 3.15's `array` module holds the `array` type, its alias `ArrayType`, and `typecodes`, a tuple of the type codes the type takes. ADR 97 made `Decimal` one name that is the type and holds its module on its class side, and ADR 145 did the same for `Struct`.

## Decision

`Array` is injected into every program beside the other mirrored names. It is Python's `array.array`, and its class side holds the rest of the `array` module.

- `Array(typecode, initializer)` builds an array from what Python's constructor takes: a collection, a `bytes`, a `bytearray`, a `memoryview`, another array, or a `str` for the type codes `u` and `w`.
- An array answers every public method of Python's `array.array` under its name and parameters, and `typecode` and `itemsize` are read-only attributes.
- It is a collection like `list`: `len`, `at`, `at_put`, `slice`, `includes`, `reversed`, `iter` and the operators `+`, `*`, `+=`, `*=`, `==` and `<` answer as on `list`, and every collection message (`do`, `map`, `filter`, `reduce`, `sum`, `sorted`, …) walks its elements.
- The elements are held as natives, as Python holds them, and answered as POOP values: an `int`, a `float`, a `complex` or a one-character `str`, by the type code. `tobytes` answers a `bytes`, and `frombytes` takes any byte-like.
- `tofile` and `fromfile` take a `File` that `Path.open` opened in binary mode (ADR 111): the disk is already reachable, and the two read and write through the same object a program reads bytes with.
- The class holds `Array.typecodes`, a `tuple` of `str`, and `Array.ArrayType`, which is `Array` itself.
- The type answers `array` to `name()`, Python's name for it, and prints as Python prints it, `array('i', [1, 2, 3])`. The injected name is PascalCase, as every mirrored module's is.

Refusals follow ADR 38. A wrong kind of element is refused in POOP's words, naming the message and the type code (`#append expects an int for an array of typecode 'i', got a str`), since CPython's sentences name neither (`'str' object cannot be interpreted as an integer`). A missing element or an empty array answers as `list` does (`array has no element equal to 9`). `tounicode` and `fromunicode` on another type code name the message instead of CPython's call (`tounicode() may only be called on unicode type arrays`). A value out of range keeps CPython's sentence (`signed char is greater than maximum`).

## Consequences

- `import array` is answered with `import is forbidden — array is already in scope as Array, as in Array("i", [1, 2])`. The general sentence lists `Array` among the injected names.
- A program's own class named `Array` is refused as a shadow of an injected name.
- `Array.name()` answers `array`, not the name a program writes; a sentence about an array names it `array`, as CPython does.
- A method a later Python adds to `array.array`, or a name it adds to the module, fails `tests/test_types/test_array.py` until POOP answers it.
