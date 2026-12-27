# 287. A program's protocol methods answer the messages Python's builtins stand for

Date: 2026-12-17

## Status

Accepted

Amends [52. Native-demanding protocol slots are adapted at class build](0052-native-demanding-protocol-slots-are-adapted-at-class-build.md)

Amends [263. An f-string is a template sent `format`, and unary minus and plus are messages](0263-an-f-string-is-a-template-sent-format-and-unary-minus-and-plus-are-messages.md)

Amended by [304. A class read by index is walked, and one with keys is a mapping](0304-a-class-read-by-index-is-walked-and-one-with-keys-is-a-mapping.md)

Amended by [348. A caught error stands for the exception its class describes](0348-a-caught-error-stands-for-the-exception-its-class-describes.md)

## Context

POOP refuses `next(x)`, `x in c`, `c[k]`, `c[k] = v`, `abs(x)`, `round(x)`, `reversed(x)`, `divmod(x, d)`, `pow(x, e)` and `~x`, and each refusal names a message that takes its place. The library's own types answer those messages. A program's class that defined the slot behind one of them in Python's way, `__next__`, `__contains__`, `__getitem__`, `__setitem__`, `__abs__`, `__round__`, `__reversed__`, `__divmod__`, `__pow__` or `__invert__`, answered none of them: `C().next()` was refused with `C does not understand #next`, and the Python spelling was refused by its validator. The slot was written and had no way to be reached. Only `__len__`, `__iter__`, `__neg__` and `__pos__` were given their message where the class is built (ADR 52, ADR 263).

An object that is its own iterator, `__iter__` answering `self`, could not be walked either: `iter` answered the object, which answers none of `do`, `map` or `filter`, the messages POOP walks with in place of `for`.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- A program's class that defines one of these slots, and not the message, answers the message, which runs Python's builtin or operator on the object:

  | Slot | Message |
  |---|---|
  | `__next__` | `next()`, `next(default)` |
  | `__contains__` | `includes(x)` |
  | `__getitem__` | `at(k)` |
  | `__setitem__` | `at_put(k, v)`, answering the receiver |
  | `__abs__` | `abs()` |
  | `__round__` | `round()`, `round(n)` |
  | `__reversed__` | `reversed()` |
  | `__divmod__` | `divmod(d)` |
  | `__pow__` | `pow(e)`, `pow(e, m)` |
  | `__invert__` | `bit_invert()` |

- `round(None)` and `pow(e, None)` pass no argument, as `round(x, None)` and `pow(x, e, None)` do in Python.
- A message the class defines itself wins over the slot's, as for `len` and `negated`.
- `iter` on a class whose iterator is one the program wrote answers an `iterator` that walks it, which answers the collection protocol. An iterator from the library, such as `xs.iter()`, is answered as it is.

## Consequences

- A Python class with these methods runs under POOP with the messages the refusals already name.
- `C().iter()` is not `C()` itself, where Python's `iter(c) is c` holds; the difference is what lets the object be walked without `for`.
- Only a program's class is given the messages. The library's types define their own.
