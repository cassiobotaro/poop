# 348. A caught error stands for the exception its class describes

Date: 2026-12-27

## Status

Accepted

Amends [25. `Error` wraps a caught exception and honours suppression](0025-error-wraps-a-caught-exception-and-honours-suppression.md)

Amends [287. A program's protocol methods answer the messages Python's builtins stand for](0287-a-program-s-protocol-methods-answer-the-messages-python-s-builtins-stand-for.md)

## Context

A handler receives an `Error`, which forwarded only the fields the exception's `__init__` had stored. Everything else a program's class defines was lost once the exception was caught: `e.retryable()`, a property and a class constant were refused as not understood, `e.where = "outer"` was refused as state on a value, and `list(e)` or `e == other` ignored the slots the class wrote. The exception a program built and raised was not equal or identical to the one it caught, so `errors.includes(e)` missed it. Python's `except E as e` names the exception itself.

`iter` answers a cursor over a program's own iterator (ADR 287), and that cursor refused the iterator's other methods in the same way.

## Decision

- A caught error answers what a program's class defines, methods, properties and constants, with the exception as `self`. `dir`, `has_attr` and `get_attr` see the same names, and a `does_not_understand` the class writes is asked last.
- Assigning or deleting an attribute of a caught error does it to the exception.
- `==`, `is_identical` and their opposites compare the exception, against a caught error or the exception itself. An `__eq__` the class writes decides `==`.
- The protocol slots a program's class writes (`__iter__`, `__bool__`, `__call__`, `__lt__`, `__add__` and the rest) and its `__repr__` answer for the caught error.
- `Copy`, `Functools.singledispatch`, `Dataclasses` and a generator's `throw` take a caught error as its exception.
- The cursor `iter` answers for a program's iterator forwards the names that iterator's class defines and those it holds.

## Consequences

- What an `Error` answers itself still wins: `message`, `kind`, `cause`, `context`, `raise_`, `args` and `add_note` are its own (ADR 328), so a field a class calls `message` is read as `e.message()` answers it, not as `e.message`.
- `str(e)` keeps the kind in front, `Http: gone`, as ADR 25 decided.
- `Weakref` and `Pickle` still refuse a caught error.
