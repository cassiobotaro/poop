# 239. Unittest runs class and module fixtures

Date: 2026-12-13

## Status

Accepted

Amends [196. Unittest runs a program's test cases](0196-unittest-runs-a-program-s-test-cases.md)

## Context

ADR 196 left `setUpClass` and `tearDownClass` out of `Unittest.TestCase`, and `main` never looked for `setUpModule` or `tearDownModule`. A program that defined them got no error: the methods were never called, so a test that read what `setUpClass` set failed with a confusing `AttributeError`, and a connection `tearDownClass` should have closed stayed open. POOP allows `@classmethod`, so a program can write the fixtures as a Python program does.

## Decision

`Unittest.TestCase` answers `setUpClass` and `tearDownClass` as class methods that do nothing, and a program overrides them with `@classmethod`. CPython's runner calls them once around a class's tests, so a failure is reported as `ERROR: setUpClass (__main__.TestSum)`, and a `SkipTest` raised there skips the class.

A block the program binds to `setUpModule` or `tearDownModule`, `setUpModule = lambda: ...`, runs once around the run. CPython's suite reads these off the module a test class names. For the run, `sys.modules["__main__"]` is a module that holds the program's two blocks, and the interpreter's own `__main__` is put back after.

## Consequences

- A program shares an expensive fixture across a class or a whole run, as a Python program does.
- A fixture's failure is reported under `__main__`, as a script's is, though a test's own name still leaves the module out (ADR 196).
- `addCleanup`, `addClassCleanup` and `addModuleCleanup` are still left out.
