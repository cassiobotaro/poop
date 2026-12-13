# python-syntax Specification

## Purpose

Python syntax that POOP once refused and now runs as Python does, under the
project owner's rule that POOP behaves as Python does and guards only
introspection and the interpreter's internals.

## Requirements

### Requirement: A walrus binds a name and answers its value
A program SHALL be able to write `(name := value)`, which binds `name` in the
scope it is written in and answers `value`, as in Python (ADR 343). A walrus
SHALL NOT rebind a POOP builtin or namespace name, as an assignment cannot.

#### Scenario: At the top of a program
- **WHEN** a program runs `(n := 10).print()` and then `(n + 1).print()`
- **THEN** it prints `10` and `11`

#### Scenario: Inside a block
- **WHEN** a program runs `f = lambda x: (y := x * 2) + y` and `f(3).print()`
- **THEN** it prints `12`

#### Scenario: A POOP name
- **WHEN** a program contains `(Object := 5)`
- **THEN** validation fails with `'Object' is a POOP builtin name; it cannot be rebound`

### Requirement: del removes a name or an attribute
A program SHALL be able to write `del name` and `del obj.attribute`, with
several targets removed from left to right, as in Python (ADR 344). A failed
removal SHALL be refused in POOP's words, and `del` of a name POOP binds SHALL
be refused at validation, as rebinding it is. `del obj[key]` SHALL be refused
with `pop` as its substitute.

#### Scenario: An attribute and a name
- **WHEN** a method runs `del self.x` and then `self.has_attr("x").print()`
- **THEN** it prints `False`

#### Scenario: An attribute that is not there
- **WHEN** a program runs `del c.nope` on an instance of its class `C`
- **THEN** it fails with `C has no attribute 'nope' to remove`

#### Scenario: A value
- **WHEN** a program runs `del [1].append`
- **THEN** it fails with `list is a value — it holds no state of its own; only an object of a class you defined can be given one`

#### Scenario: A POOP name
- **WHEN** a program contains `del Object`
- **THEN** validation fails with `'Object' is a POOP builtin name; it cannot be deleted`

#### Scenario: An entry of a collection
- **WHEN** a program contains `del d["a"]`
- **THEN** validation fails with `del obj[key] is forbidden — use obj.pop(key) instead`

### Requirement: printf-style % fills a template
`str`, `bytes` and `bytearray` SHALL answer `template % values` as Python's do,
a `tuple` filling the fields in order and a mapping filling `%(name)s`
(ADR 345). A refusal SHALL call the template a template.

#### Scenario: A tuple
- **WHEN** a program runs `("%s is %d" % ("a", 3)).print()`
- **THEN** it prints `a is 3`

#### Scenario: A mapping
- **WHEN** a program runs `("%(n)s=%(v).2f" % {"n": "pi", "v": 3.14159}).print()`
- **THEN** it prints `pi=3.14`

#### Scenario: Too few values
- **WHEN** a program runs `"%d %d" % (1,)`
- **THEN** it fails with `not enough arguments for template (got 1)`

### Requirement: A format field reads attributes and items
`str.format` and `format_map` SHALL read `{0.name}` and `{0[key]}` as Python's
do, and SHALL refuse a field that reaches an attribute whose name starts with
`_` (ADR 345).

#### Scenario: An attribute and an item
- **WHEN** a program runs `"{0.real} {1[0]}".format(5, [7]).print()`
- **THEN** it prints `5 7`

#### Scenario: A dunder
- **WHEN** a program runs `"{0.__class__}".format(5)`
- **THEN** it fails with `{0.__class__} is forbidden — __class__ starts with _, and a format field reaches no name a program cannot send`

### Requirement: An f-string is a template sent format
An f-string SHALL run as a template sent `format`, with its conversions, specs
and nested specs, and a t-string SHALL stay refused (ADR 346).

#### Scenario: A conversion and a nested spec
- **WHEN** a program runs `name = "ann"`, `w = 7` and `f"{name!r:>{w}}|".print()`
- **THEN** it prints `  'ann'|`

#### Scenario: A debugging field
- **WHEN** a program runs `x = 5` and `f"{x=}".print()`
- **THEN** it prints `x=5`

#### Scenario: A t-string
- **WHEN** a program runs `t"{1}"`
- **THEN** it is refused with `t-strings are forbidden`

### Requirement: Unary minus and plus are messages
`-x` SHALL be sent as `x.negated()` and `+x` as `x.positive()`, a negative
number literal staying a literal, and a program's class that defines `__neg__`
or `__pos__` SHALL answer the matching message (ADR 346).

#### Scenario: A name
- **WHEN** a program runs `x = 5`, `(-x).print()` and `(+x).print()`
- **THEN** it prints `-5` and `5`

#### Scenario: A class with the slots
- **WHEN** a program's class `V` defines `__neg__` answering `V(-n)` and runs `(-V(4)).print()`
- **THEN** it prints `V(-4)`

#### Scenario: A value without the message
- **WHEN** a program runs `-"text"`
- **THEN** it fails with `str does not understand #negated`

### Requirement: A method or block that yields answers a generator
A method, static method, class method, property getter or block with `yield`
in it SHALL answer a `generator`, an iterator that also answers `send`,
`throw` and `close`; a `yield` that `next` resumed SHALL answer `None`, a
`return` value SHALL be the `value` of the ending `StopIteration`, and a
class that defines `__iter__` SHALL answer `iter` (ADR 347).

#### Scenario: An iteration slot that yields
- **WHEN** a program's class defines `__iter__` with `yield from range(self.n)` and runs `list(Seq(3)).print()`
- **THEN** it prints `0 1 2`

#### Scenario: send
- **WHEN** a generator's body is `got = yield "ready"` then `yield got`, and a program sends it `None` and then `5`
- **THEN** the sends answer `ready` and `5`

#### Scenario: The return value
- **WHEN** a generator ends with `return "end"` and a program catches the `StopIteration` its last `next` raises
- **THEN** the error's `value` is `end`

#### Scenario: Looked ahead
- **WHEN** a program asks a generator `has_next` and then sends it a value
- **THEN** it fails with `generator holds a value #has_next looked ahead to — send #next for it before #send`

### Requirement: An async method that yields answers an async generator
An `async def` method with `yield` in it SHALL answer an `async_generator`
whose `anext`, `asend`, `athrow` and `aclose` answer coroutines, and whose
`do(block)` and `Async.for_each(iterable, block)` answer a coroutine that
runs `block` on each value, awaiting a coroutine it answers (ADR 350). An
exhausted one SHALL raise `StopAsyncIteration` at `anext` unless a default
is given. `yield from` in an `async def` SHALL be refused, as Python refuses
it.

#### Scenario: Walking an async generator
- **WHEN** a program's `async def count(self)` yields `1` and `2`, and `Async.run` awaits `self.count().do(lambda x: x.print())`
- **THEN** it prints `1` and then `2`

#### Scenario: Past the end
- **WHEN** a program awaits `g.anext("done")` on an exhausted async generator
- **THEN** it answers `done`

#### Scenario: yield from in an async method
- **WHEN** a program's `async def` method holds `yield from xs`
- **THEN** it is refused with `yield from in an async method is forbidden, as in Python — yield each value with yield`
