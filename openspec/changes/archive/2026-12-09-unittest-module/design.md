# Design

The decision, its alternatives and its consequences are ADR 278
(`doc/adr/0278-unittest-runs-a-program-s-test-cases.md`). This file keeps
what is specific to the change.

## 1. `Unittest` is built like `Subprocess`

`poop/types/unittest_.py` holds a `@final` class
`Unittest(Object, name="Unittest")` with `__slots__ = ()`, a `__new__` that
refuses, `main` as a `@staticmethod`, and `TestCase` and `SkipTest` as class
attributes. `poop/transformers/unittest_.py` holds
`NAMESPACE = {"Unittest": Unittest}`, added to `_BINDING_SOURCES`.

## 2. The asserts

`TestCase(Object, name="TestCase")` is not final: a program subclasses it.
Each assert converts its operands with `to_python` and sends them to a fresh
native `unittest.TestCase` whose `failureException` is the `AssertionError`
mirror and whose `maxDiff` and `longMessage` are read off the POOP case. The
identity asserts and `assertIsInstance` keep the POOP objects. `assertRaises`
is POOP's own: it matches with `isinstance`, as `Try` does, since a mirror
matches its native twin only through its metaclass.

## 3. The runner

`main` reads the program's namespace as `Traceback` does, keeps the subclasses
of `TestCase`, and builds one native `unittest.TestCase` subclass for each,
whose `__init__` builds the program's instance and whose test methods,
`setUp` and `tearDown` send the same message to it. A `message` descriptor is
how a program's method sits in its class, so the test names are read off the
class dicts. CPython's `TextTestRunner` runs the suite with a result class
whose `_exc_info_to_string` is `Traceback`'s formatting.

## 4. Holding the class to the module

The test asserts `Unittest`'s names are `unittest.__all__` minus the names
ADR 278 leaves out, and that every assert is a method of `unittest.TestCase`.
