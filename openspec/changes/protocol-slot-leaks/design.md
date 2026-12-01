# Design

## Context

See `proposal.md`, *Why*, for the six findings. What shapes the fixes:

- `PoopMeta.__new__` (`poop/types/meta.py`) tells a program's class from a
  library one by `namespace["__module__"] == "__poop__"`, the name the
  executor binds to `__name__`. For such a class it wraps each slot listed in
  `_PROTOCOL_SLOTS` with `_adapted`, which unwraps the answer through
  `to_python` and refuses a wrong one by role. The table holds five slots.
- CPython composes its newer sentences with the fully qualified name of a
  class: the module, a dot and the qualified name, unless the module is
  `builtins` or `__main__`. Run on 3.15, the same class under the three
  modules gave `__poop__.A.__index__() must return an int`, and `A.__index__()
  must return an int` twice. `cloak` already puts every wrapper in `builtins`.
- After the class is built, nothing in `poop/` reads `__module__ ==
  "__poop__"`. `_reject_builtin` asks the opposite question, `== "builtins"`.
- `an_int` (`poop/types/_argument.py`) reads an integer argument through
  `operator.index`, "anything with an `__index__`", by its own docstring. Of
  37 sends that hand an object whose `__index__` answers a native `2` where an
  integer is read, 27 passed. The ten refusals are `+`, `<<` and `pow` (which
  CPython refuses for such an object too), the five converter calls (out of
  scope), `"{:d}".format(two)` and `two.hex()`, a message the object does not
  have.
- CPython deprecates an `__index__` that answers a `bool`: `must return an
  int, not bool. The ability to return an instance of a strict subclass of int
  is deprecated`.
- `Object.format` catches every `TypeError` from `builtins.format` and answers
  `no_format_spec`. `_template_refusal`, which `Str.format` uses, lets a POOP
  error through and rewords CPython's `unsupported format string passed to
  A.__format__`, but turns any other native `TypeError` into a `ValueError`
  with the same text. `_at.py` catches every `TypeError` from a sequence
  lookup the same way.
- `PoopMeta.__getattribute__` refuses a plain function read off the class
  through `instance_only` (`poop/types/_descriptor.py`), which answers `True`
  for a `FunctionType` only. `type.__getattribute__` answers a `property`
  object for the same read, and `_reflected`, behind `get_attr`, hands it out.
- `no_dunder_def` is a deny-list by ADR 17, which says what a missed entry
  costs: "one more leak, which the wording sweep catches".

## Goals / Non-Goals

**Goals:**

- A class can satisfy `__format__` and `__index__` with POOP values.
- No sentence in the six findings names a dunder, the module marker or a
  native type a program cannot hold.
- One mechanism per finding, placed where the neighbouring cases are already
  handled: the slot table, the class build, `instance_only`, the deny-list.

**Non-Goals:**

- Honouring the conversion slots, or giving messages to slots that have none
  (`proposal.md`, *Out of scope*).
- Changing the executor's marker. `__poop__` stays the name a program's class
  arrives with.

## Decisions

### 1. `__format__` and `__index__` join the adapted slots — ADR 84

ADR 84, written in the commit of group 2, amends ADR 52. In one line: the
adaptation covers every slot whose answer CPython checks, so `__format__` and
`__index__` join the table, and the two answers CPython refuses by value or by
kind (`__iter__`, a negative `__len__`) are refused by role as well.

The alternative the ADR weighs is to refuse `def __format__` and `def
__index__` in `no_dunder_def`, making the two slots unwritable instead of
satisfiable. Against it, for the ADR to draw on: `an_int` honours `__index__`
on purpose and 27 of 37 sends already read through it; CPython honours both
slots; and ADR 17 names the protocol slots as the ones a class may define.

What is specific to each slot:

- **`__format__`** is the one slot that takes an argument from CPython. The
  adapter hands the method the spec as a `Str` and unwraps the `Str` it
  answers. Role word: `format`.
- **`__index__`** accepts an `Int` or a `Boolean`, which is what `Index` in
  `poop/types/_index.py` already says an index is. The adapter hands CPython
  an exact `int`, so a `Boolean` answer raises no deprecation warning. Role
  word: `index`.
- **`__iter__`** is not unwrapped. The adapter checks that the answer's class
  has `__next__`, the one test CPython applies, and refuses otherwise with
  role word `iteration`. The hint `— send it #iter` is added only when the
  answer itself understands `iter`, so an `int` is not told to send it.
- **`__len__`** keeps its row and gains the value check: a negative `int` is a
  `ValueError`, the class CPython raises, with POOP's sentence.

### 2. A refusal the method raised is not replaced

Three catch sites replace a failure with their own sentence and would hide
the new refusals, as `Object.format` hides them today:

- `Object.format` routes its `TypeError` through `_template_refusal`, as its
  `ValueError` already goes.
- `_template_refusal` returns an unmatched `TypeError` unchanged. Only a
  `ValueError` falls through to the `format string` rewording, which is the
  only kind that sentence was written for.
- The lookup guard in `_at.py` rewords a native `TypeError` only, on the test
  `reword_if_native` and `_template_refusal` already use
  (`isinstance(type(exc), PoopExcMeta)`).

No ADR: each site already states the rule for POOP's own errors, and this
applies it where it was missing.

### 3. A program's class carries `__main__` once built — ADR 83

ADR 83, written in the commit of group 1. In one line: `PoopMeta.__new__`
still recognises a program's class by `__poop__`, and builds it with
`__module__` set to `__main__` and `__qualname__` set to its name, so CPython
names it `A` in every sentence it composes, present and future.

Alternatives the ADR weighs:

- *Strip `__poop__.` in `poop_message`.* One line at the place every report
  passes. It is the after-the-fact text matching `_message.py` calls "the
  fragile half" and keeps small, it would also rewrite a program's own string
  that happens to hold the marker, and it does nothing for `<locals>`.
- *Bind the executor's `__name__` to `__main__`.* CPython would print the bare
  name with no rewrite at build. The discriminator would then match any class
  a host script defines in its own `__main__`, where `__poop__` can only come
  from the executor.
- *Set the module to `builtins`.* `_reject_builtin` reads that value as "a
  POOP builtin" and would refuse `A.count = 5` on a program's class.

Tried before proposing, with `PoopMeta.__new__` patched in a scratch script:
the unhashable, `__index__` and `__iter__` sentences lost the marker, a class
defined inside a method read `'B'`, `A.count = 5` still worked, and 45 of the
46 examples ran. The 46th, `basics/greet.py`, reads standard input, which the
script had closed.

### 4. A property is the third kind of instance-side entry

`instance_only` answers `True` for a `property` as it does for a function. The
refusal, the re-ask in `PoopMeta.__getattr__` and the filter in
`PoopMeta.__dir__` all read through it, so the three follow from one line.
`PoopMeta.__getattribute__` tests the kind of what `type.__getattribute__`
answered before asking, and that test gains `property` beside `FunctionType`.

`_reflected` answers the property's getter, so `A.get_attr("p")` wraps it in a
block that takes the receiver. That is what it answers for a method, "the
unbound function, which takes its receiver explicitly" in its docstring. An
async property needs nothing more: `_answering_a_coroutine` has already
replaced its getter when the class is built.

No ADR: ADR 37 decided that the class side refuses instance messages, and ADR
41 what a reflective read answers. A property was the case neither listed.

### 5. Two more rows in the deny-list

`__mro_entries__` takes the creation sentence, `a class is built from its
bases alone`. `__await__` takes one of its own, `only a coroutine is awaited;
an async method answers one`, since ADR 75 makes an async method the only
source of something to await. No ADR: ADR 17 already decides that a missed
entry is added.

## Risks / Trade-offs

- [Something outside `poop/` reads `__module__ == "__poop__"` on a built
  class] → `tests/test_types/test_meta.py` builds one by hand under that name,
  which is still how a class arrives. Task 1.1 greps `tests/` for any reader
  of the built value.
- [Something in CPython resolves a class claiming `__main__` through that
  module] → No case was found: the examples ran under the patched build, and
  the gate of group 1 runs the whole suite on the real one.
- [A nested class loses its path in CPython's sentences] → Intended: `A.B.name()`
  already answers `B`, and the report quotes the line.
- [Adapting `__index__` makes a program's object valid wherever `an_int`
  reads] → That is `an_int`'s documented contract. The converters keep
  refusing it, which stays out of scope and is recorded in the proposal.
- [`A.dir()` and `:methods A` stop listing a property] → Intended, by the rule
  `PoopMeta.__dir__` states for methods: a list of what this receiver
  understands.
- [An extra test on every class attribute read] →
  `PoopMeta.__getattribute__` gains one identity comparison on the path that
  already does one. Task 5.2 times a class-attribute read before and after.
- [`:explain` and the doc counts] → `__mro_entries__` and `__await__` add
  messages to an existing validator, so the validator count in `README.md`
  does not move; `tests/test_repl.py` checks that `:explain` covers every
  message a validator composes (ADR 56), and task 4.2 runs it.
