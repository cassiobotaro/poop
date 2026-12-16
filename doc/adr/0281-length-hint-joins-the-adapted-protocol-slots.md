# 281. Length hint joins the adapted protocol slots

Date: 2026-12-14

## Status

Accepted

Amends [52. Native-demanding protocol slots are adapted at class build](0052-native-demanding-protocol-slots-are-adapted-at-class-build.md)

## Context

A program's class answers CPython's protocol slots with POOP values, and the slots that demand a native are adapted where the class is built (ADR 52, ADR 84). `__length_hint__` was not among them. `Operator.length_hint(obj)` on a class that defined it was refused with CPython's `H.__length_hint__() must return an int, not int`, which calls the `int` the method answered the thing that is not an `int`.

CPython answers the default when the hint itself raises a `TypeError`, so a refusal the adapter raised from inside the call would be swallowed and the default answered for any wrong hint.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- `__length_hint__` is an adapted slot: an `int` it answers reaches CPython as the native, and a negative one is refused with `H's length hint must not be negative, got -1`, a `ValueError` as CPython's is.
- An answer that is not an `int` is handed to CPython unchanged, and `Operator.length_hint` words CPython's refusal by the role: `H's length hint must be an int, got a str`.
- A `TypeError` the hint itself raises answers the default, as in Python.

## Consequences

- A Python class with `__length_hint__` runs unchanged under `Operator.length_hint`.
- No wrapper in `poop/types/` declares the slot; only a program's class is adapted.
