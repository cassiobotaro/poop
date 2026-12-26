# 147. Copy is an injected class mirroring the copy module

Date: 2026-12-08

## Status

Accepted

Amended by [307. A program's copy and template hooks are handed POOP values](0307-a-program-s-copy-and-template-hooks-are-handed-poop-values.md)

Amended by [335. A copy holds a storage of its own](0335-a-copy-holds-a-storage-of-its-own.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. A POOP program that needs a copy of a nested list, of a board in a game or of an object of its own writes one by hand, and `import copy` is refused (ADR 9). `list.copy` and `dict.copy` exist, as in Python, and copy one level of a collection.

The project owner asked for `copy` under the rules set for `Math`: the module is a class, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `object` has no `copy`, `deepcopy` or `replace`, so the functions stay on the module.

`copy.__all__` holds `copy(x)`, `deepcopy(x, memo=None)`, `replace(obj, /, **changes)` and the exception `Error`. A class customises what they do through `__copy__`, `__deepcopy__` and `__replace__`, dunders a POOP class cannot define (ADR 31).

## Decision

`Copy` is injected into every program beside the other injected classes. It has no instances.

- `copy`, `deepcopy` and `replace` are messages of the class and answer what Python's answer: `Copy.deepcopy(xs)` is a new `list` holding copies of what `xs` holds. A program's own class is copied as Python copies any object, attribute by attribute.
- `deepcopy` takes no `memo`. The memo is the state the `__deepcopy__` protocol threads through a copy, and nothing in a POOP program can read it.
- `replace` takes what Python's takes: a dataclass instance, a named tuple, and the `Date`, `Time` and `DateTime` whose Python twins answer `__replace__`. A POOP date is replaced as its twin is and answered back as POOP's.
- `Error` is `copy.Error`'s mirror, under `Exception`, reached as `Copy.Error`.

A value `copy` cannot rebuild is refused in POOP's words (ADR 38), naming the message and the value's class: `#copy cannot copy a File`, `#replace cannot copy an int`. CPython's own sentences, `cannot pickle '_io.TextIOWrapper' object` and `replace() does not support int objects`, name a protocol, a native class and a call; and a POOP value a module answers, a `File` or a compiled `Pattern`, has no constructor for `copy` to call, so its own refusal would talk about constructing one. A field a dataclass lacks is named as the field: `#replace has no field 'z' to change on a Point`, where CPython names `Point.__init__()`. A named tuple keeps its own sentence, `Got unexpected field names: ['z']`, which names no construct, and so does a value a date refuses (`month must be in 1..12, not 13`).

## Consequences

- `import copy` is answered with `import is forbidden — copy is already in scope as Copy, as in Copy.deepcopy(xs)`. The general sentence lists `Copy` among the injected names.
- A program's own class named `Copy` is refused as a shadow of an injected name.
- A program cannot change how its class is copied; a class that must not share some attribute builds its copy in a message of its own.
- `tests/test_types/test_copy.py` holds `Copy` to `copy.__all__`: a name a later Python adds fails it until `Copy` answers it.
