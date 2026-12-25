# 324. subTest answers a manager With enters

Date: 2026-12-25

## Status

Accepted

Amends [196. Unittest runs a program's test cases](0196-unittest-runs-a-program-s-test-cases.md)

## Context

ADR 196 left `subTest` out of `Unittest.TestCase`. A test that checks many values with one assert stops at the first that fails, and the report does not say which value it was. ADR 286 makes the gap a bug.

In Python `subTest` answers a context manager: `with self.subTest(n=n): ...`. ADR 196 turned `assertRaises`, a manager too, into a message that takes a block. `subTest` could follow it, as `self.subTest(lambda: ..., n=n)`, or answer a manager for `With`, as `Contextlib`'s and `Tempfile`'s classes do.

## Decision

`self.subTest(msg, **params)` answers a manager that `With` enters:

`With(lambda: self.subTest(n=n)).do(lambda _: self.assertEqual(n % 2, 0))`

The signature stays Python's: a block as the first argument would take the place of `msg`. `assertRaises` keeps its block, which Python's has too.

The manager is the running native test's own, so CPython's runner names each failure, counts it and lets the test go on, and stops at the first with `failfast`. A case the runner did not build lets the failure through, as in Python.

## Consequences

A failure is reported as `FAIL: test_even (T.test_even) [msg] (n=3)`, with the parameters shown as Python shows them.

`addCleanup`, `assertLogs`, `assertWarns` and the runner's classes are still left out.
