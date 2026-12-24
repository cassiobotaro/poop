# 297. Two dataclasses of different classes are unequal in POOP's false

Date: 2026-12-24

## Status

Accepted

Amends [125. dataclass is the one decorator a class takes](0125-dataclass-is-the-one-decorator-a-class-takes.md)

## Context

`@dataclass` generates an `__eq__` that compares two objects of the class and answers `NotImplemented` for any other. POOP wraps it so a comparison answers a POOP `bool`, and let the `NotImplemented` through. Two dataclasses of different classes, `A(1) == B(1)`, or one and its subclass, each declined the other, and Python then answered `False` itself. That is a native: `(A(1) == B(1)).if_true(…)` failed with `bool does not understand #if_true — it is Python's own object and answers no POOP message`.

## Decision

- A generated `__eq__` that declines answers as every other `__eq__` does (ADR 296): it asks the other operand when its class wrote an `__eq__`, and answers POOP's `false` otherwise.
- A generated `__eq__` is not one a program wrote. It would decline too, so nothing asks it.
- The generated `<`, `<=`, `>` and `>=` still decline, so two classes that do not order are refused.

## Consequences

- `A(1) == B(1)` is a `False` that answers POOP's messages.
