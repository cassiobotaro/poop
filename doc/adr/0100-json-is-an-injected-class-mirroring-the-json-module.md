# 100. Json is an injected class mirroring the json module

Date: 2026-12-07

## Status

Accepted

Amended by [213. Json checks a cycle only when check_circular asks](0213-json-checks-a-cycle-only-when-check-circular-asks.md)

Amended by [246. Json writes files and takes a program's coder](0246-json-writes-files-and-takes-a-program-s-coder.md)

## Context

A POOP program cannot read or write JSON. `import json` is refused (ADR 9), and no POOP type answers a JSON text. ADRs 94 and 95 mirrored `math` and `random` as injected classes and left any other module to its own decision.

The project owner asked for `json`, built as `Math` and `Random` are: a class named after the module, injected with no import, whose functions are class-side messages under Python's names and parameters. ADR 94's rule applies: a message a POOP type answers has a Python builtin or a method of the Python type behind it. Python's `str`, `dict` and `list` have no JSON method.

Of `json`'s public names, `dumps` and `loads` work on values. `dump` and `load` write to and read from a file object, and POOP has no file I/O. `JSONEncoder` and `JSONDecoder` are classes a program instantiates or subclasses, and `cls=` exists to hand one to `dumps` or `loads`. `JSONDecodeError` is a subclass of `ValueError`. ADR 96 made `statistics.StatisticsError` an attribute of `Statistics`, built under `ValueError`'s mirror.

POOP's wrappers do not subclass the natives: `Int` is not an `int`, so `json.dumps` would refuse every POOP value it is handed.

## Decision

`Json` is injected into every program beside `Try`, `With`, `Async`, `AsyncWith`, `Math`, `Random` and `Statistics`. It has no instances.

`Json.dumps(obj, *, skipkeys, ensure_ascii, check_circular, allow_nan, indent, separators, default, sort_keys)` and `Json.loads(s, *, object_hook, parse_float, parse_int, parse_constant, object_pairs_hook, array_hook)` mirror `json.dumps` and `json.loads` with every parameter but `cls` and `**kw`. `dumps` takes POOP values and answers a `str`. `loads` takes a `str`, a `bytes` or a `bytearray` and answers POOP values. Each hook is a block that receives and answers POOP values.

`Json.JSONDecodeError` is an attribute, as `Statistics.StatisticsError` is: an exception class built under `ValueError`'s mirror, with `json`'s constructor `(msg, doc, pos)`. `dump`, `load`, `JSONEncoder` and `JSONDecoder` are not mirrored.

`dumps` walks its argument into natives before `json` sees it: `none`, `bool`, `int`, `float` and `str` become their natives, a `list` or a `tuple` a native list or tuple, a `dict` or a `frozendict` a native dict. Anything else reaches `default` as the POOP object it is. The walk refuses a container that holds itself with `json`'s sentence, `Circular reference detected`, whatever `check_circular` says.

Refusals follow ADR 38: a wrong kind of argument in POOP's words (`#dumps's indent must be none, an int or a str, got a float`), and `json`'s own sentences raised as the mirrors (`Object of type set is not JSON serializable`, `Expecting value: line 1 column 1 (char 0)`), with POOP's type name where the sentence names one. A malformed text raises `Json.JSONDecodeError`.

## Consequences

- `import json` is answered with `import is forbidden — json is already in scope as Json, as in Json.dumps([1, 2])`.
- POOP mirrors four stdlib modules, with `statistics` (ADR 96). ADR 9's ban on `import` stands, and each further module is its own decision.
- A program cannot write JSON to a file or read it from one, as it cannot write or read anything else.
- `except_(Json.JSONDecodeError, …)` catches a malformed text, and so does `except_(ValueError, …)`, as in Python.
- `check_circular=False` does not let a cycle through. Python would recurse until it raised `RecursionError`.
- A name a later Python adds to `json.__all__` fails `tests/test_types/test_json.py` until `Json` answers it or the test lists it as left out.
