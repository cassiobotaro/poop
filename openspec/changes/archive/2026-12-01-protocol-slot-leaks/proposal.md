# Proposal

## Why

ADR 52 adapted the five protocol slots CPython reads itself (`__str__`,
`__repr__`, `__bool__`, `__hash__`, `__len__`), so a program's class can
answer them with POOP values. CPython reads more slots than those five, and a
class may define them. An inventory of every dunder a class can define found
six places where CPython's side of that exchange still shows.

1. **`__format__` cannot be satisfied.** The spec arrives as a native `str`,
   so `spec.print()` answers `'str' object has no attribute 'print'`. A `Str`
   answer is refused with `__poop__.A.__format__() must return a str, not
   str`. `A().format("z")` hides that refusal under `A takes no format spec —
   only a number, a string or bytes does`, and hides a `TypeError` the method
   raised itself the same way.
2. **`__index__` cannot be satisfied either.** `an_int`, the guard behind
   almost every message that takes an integer, already honours it on purpose.
   An `Int` answer is refused with `__poop__.A.__index__() must return an int,
   not int` by `range(A())` and `"ab" * A()`, and `[1, 2, 3].at(A())` reports
   `list.at expects an int index, got an A` for an object that offers one.
3. **A wrong iterator and a negative length are refused in CPython's words.**
   `__iter__` answering a list reads `__poop__.A.__iter__() must return an
   iterator, not list`, and `__len__` answering `-1` reads `__len__() should
   return >= 0`.
4. **CPython names a program's class with its module.** The executor marks a
   program's classes with the module name `__poop__`, and CPython prints a
   class's module in front of its name unless the module is `builtins` or
   `__main__`. An object with `__eq__` and no `__hash__`, put in a set, reads
   `cannot use '__poop__.A' as a set element (unhashable type: 'A')`. A class
   defined inside a method reads `'__poop__.A.m.<locals>.B'`.
5. **A `property` read off the class is a naked native.** `A.p.print()`
   answers `'property' object has no attribute 'print'`, where a method read
   the same way answers `A does not understand #p — #p asks an instance; send
   it to one`. `A.get_attr("p")` hands the same native out.
6. **Two dunders the deny-list missed.** `__mro_entries__` is a creation hook
   CPython hands a native tuple (`'tuple' object has no attribute
   'class_name'`). `__await__` cannot be written from inside the language: it
   must answer an iterator the event loop understands, and a POOP iterator
   reads `Task got bad yield: 1`.

Items 1 to 3 name the dunder, which ADR 44 forbids a diagnostic to do, and
items 1 and 2 contradict themselves the way ADR 52 describes.

## What Changes

- **`__format__` and `__index__` join the adapted slots.** A class's
  `__format__` receives the spec as a `Str` and answers a `Str`; its
  `__index__` answers an `Int` or a `Boolean`. A wrong answer is refused by
  role: `A's format must be a str, got an int`, `A's index must be an int, got
  a str`. `A().format(spec)` stops hiding the method's own failure.
- **A wrong iterator and a negative length are refused by role.** `A's
  iteration must be an iterator, got a list — send it #iter`, and `A's length
  must not be negative, got -1`.
- **A program's class is named as POOP names it.** Once built, it carries the
  module `__main__` and its own name as qualified name, so every CPython
  sentence that names it reads `A`: `cannot use 'A' as a set element
  (unhashable type: 'A')`.
- **A property read off the class is refused as the instance message it is**,
  with the sentence a method gets. `A.get_attr("p")` answers a block that
  takes the receiver, as it does for a method, and `A.dir()` stops listing it.
- **`no_dunder_def` refuses `__mro_entries__` and `__await__`.**
- **Two new ADRs**, 83 and 84: how a program's class is named, and the slots
  that join ADR 52's adaptation. `design.md` gives the alternatives.
- **`MIGRATION.md`** gains a table of the protocol slots a class may define
  and what each must answer, which it never had, and the two new rows under
  *Banned constructs*.

Nothing a working program does today changes: every case above fails now.

## Capabilities

### New Capabilities
- `protocol-slots`: what a program's class and CPython hand each other through
  the protocol slots the class defines, and how a failure there is worded. It
  starts with the behaviour this change adds; ADR 52's five slots were never
  specified and are not backfilled.

### Modified Capabilities
- `method-blocks`: adds the requirement that a property read off the class is
  refused as an instance message, and what the reflective read answers.
- `no-dunder-def-validator`: adds the requirement that `__mro_entries__` and
  `__await__` cannot be defined.

## Impact

- Code: `poop/types/meta.py` (the slot table, the adapter, the class build,
  the class-side lookup), `poop/types/_descriptor.py` (`instance_only`),
  `poop/types/object.py` (`format`), `poop/validators/no_dunder_def.py`.
- Tests: `tests/test_types/test_meta.py`, `tests/test_types/test_object.py`,
  `tests/test_validators/test_no_dunder_def.py`, and the failing programs of
  `tests/test_no_python_wording.py`.
- Docs: `MIGRATION.md`, `doc/adr/0083-*.md`, `doc/adr/0084-*.md`.
- The executor's marker stays `__poop__`; only what a class carries after it
  is built changes, so the one test that builds a class by hand under that
  name still describes how a program's class arrives.

## Out of scope

- **The conversion slots.** `int(x)`, `float(x)`, `complex(x)` and `bytes(x)`
  refuse an object that defines `__int__`, `__float__`, `__complex__` or
  `__bytes__` (`cannot convert A to int`), and a `dict` subclass never sees its
  `__missing__` called. CPython honours all five. Each converter would need to
  consult the slot, which is a change to the converters and a decision of its
  own.
- **Slots no message reaches.** `__getitem__`, `__contains__`, `__neg__`,
  `__abs__`, `__round__`, `__reversed__` and `__next__` can be defined, and no
  message sends them: ADR 52 gave `__len__` its `len` and stopped there.
  Whether such a class gains `at`, `includes` or `negated` is a design question
  for a change of its own.
- **`A takes no format spec — only a number, a string or bytes does`.** The
  sentence stays for a class that defines no `__format__`. It cannot name the
  slot (ADR 44), so it does not say that a class may define one;
  `MIGRATION.md` does.
- **A method's qualified name in an arity refusal.** `A.m.<locals>.B.n() takes
  1 positional argument but 3 were given` comes from the function, not the
  class, and belongs to ADR 45.
- **`property 'p' of 'A' object has no setter`.** Assigning to a property on an
  instance keeps CPython's sentence, which offers a setter no program can
  write. It goes to the wording audit with the rest of the CPython wording
  found in the same exploration.
