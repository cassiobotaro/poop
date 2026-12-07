# Design

The decision, its alternatives and its consequences are ADR 100
(`doc/adr/0100-json-is-an-injected-class-mirroring-the-json-module.md`).
This file keeps what is specific to the change.

## 1. `Json` is built like `Random`

`poop/types/json_.py` holds a `@final` class `Json(Object, name="Json")` with
`__slots__ = ()` and a `__new__` that refuses. Its two functions are
`@staticmethod`s. `poop/transformers/json_.py` holds
`NAMESPACE = {"Json": Json}`, added to `_BINDING_SOURCES`, which also reserves
the name against shadowing.

## 2. Encoding: POOP values in, natives to `json`

POOP's wrappers do not subclass the natives (`Int` is not an `int`), so
`json.dumps` cannot be handed a POOP value. `dumps` walks the value first:
`none`, a `bool`, an `int`, a `float` and a `str` become their natives; a
`list` and a `tuple` become a native list and tuple; a `dict` and a
`frozendict` become a native dict, their keys walked the same way. Anything
else is left as the POOP object it is, so `json` hands it to `default`.

The walk tracks the containers it is inside, so a list that holds itself is
refused with `json`'s own `Circular reference detected` rather than
recursing until the stack gives out. It does so whatever `check_circular`
says: with the check off, Python's `json` recurses into a `RecursionError`,
which is not a behaviour worth mirroring. `check_circular` is accepted and
guarded for parity.

`default` is always passed to `json`. With no block, it raises `json`'s own
sentence, `Object of type set is not JSON serializable`, with the POOP type's
name; with a block, the block receives the POOP object and its answer is
walked as in the first paragraph.

## 3. Decoding: natives out of `json`, POOP values to the program

`loads` takes a `str`, a `bytes` or a `bytearray`, unwrapped to the native.
Each hook a program passes is wrapped: the hook's native argument is turned
into a POOP value with `to_poop` (a `str` for the `parse_*` hooks, a `dict`
for `object_hook`, a `list` of pairs for `object_pairs_hook`, a `list` for
`array_hook`), and its answer is kept as is. The result of `json.loads` goes
through `to_poop`, which leaves the POOP values the hooks answered unchanged.

## 4. Arguments

The flags (`skipkeys`, `ensure_ascii`, `check_circular`, `allow_nan`,
`sort_keys`) take a `bool`. `indent` takes `none`, an `int` or a `str`.
`separators` takes `none` or a `tuple` or `list` of two `str`. Each hook takes
`none` or a block. A wrong kind is refused in POOP's words, naming the message
and the parameter.

## 5. Refusals

A `JSONDecodeError` from `json` (`Expecting value: …`) is raised as
`Json.JSONDecodeError`, a class attribute built as `Statistics.StatisticsError`
is: a `PoopExcMeta` class under `ValueError`'s mirror and `json`'s own class,
keeping `json`'s constructor `(msg, doc, pos)` with the three unwrapped. Any
other `ValueError` from `json` (`Circular reference
detected`, `Out of range float values are not JSON compliant: nan`, a bad
UTF-8 byte in a `bytes`) is raised as the `ValueError` mirror with `json`'s
sentence; a `TypeError` (`keys must be str, int, float, bool or None, not
tuple`) as the `TypeError` mirror. A mirror a block raised passes through
unchanged.
