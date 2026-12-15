# 261. del removes a name or an attribute, as in Python

Date: 2026-12-13

## Status

Accepted

Amends [24. `Str` and `Dict` join the iterable mixin; subscripts follow the AST context](0024-str-and-dict-join-the-iterable-mixin-subscripts-follow-the-ast-context.md)

Amends [145. Email is an injected class mirroring the email package](0145-email-is-an-injected-class-mirroring-the-email-package.md)

Amended by [282. An email message answers pop](0282-an-email-message-answers-pop.md)

## Context

`no_del` refused every `del` statement with `del is forbidden — objects have no explicit destruction`. `del` destroys nothing in Python either: it unbinds a name or removes an attribute, and `Object.del_attr` already did the second as a message.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

Three things stood in the way of the statement as CPython runs it. CPython words a failed removal as `'list' object attribute 'append' is read-only` and `'C' object has no attribute 'nope'`, phrases no program writes. `del Object` would unbind the mangled global every class statement reads. And an `Object.__delattr__` that rewords the failures gives every instance a Python-level attribute slot, which slows every assignment in the language and changes CPython's own sentence for an assignment to a value.

## Decision

`no_del` is removed. `del name` and `del obj.attribute` run as in Python, removing their targets from left to right.

- `DelTransformer` rewrites `del obj.name` to a call of `remove_attribute`, the function `del_attr` runs too, so both refuse in the same words: `C has no attribute 'nope' to remove`, `C computes #p — it cannot be deleted` for a property with no deleter, and the sentence for a value that holds no state. A frozen dataclass's `FrozenInstanceError` passes as it is. A name the compiler would mangle, `self.__count`, is mangled by the rewrite.
- `PoopMeta.__delattr__` refuses `del C.name` on the terms `__setattr__` refuses an assignment: a message every class answers, then a class POOP defines. Class-side `del_attr` reaches it.
- `no_builtin_shadow` and `no_namespace_shadow` refuse `del` of a name they protect, as they refuse rebinding it.
- `del obj[key]` stays refused with the subscript, and `no_subscript` names `pop` as its substitute: `del obj[key] is forbidden — use obj.pop(key) instead`.
- `del` inside a block is a syntax error, as any statement is, and the hint says to write it on a line of its own or send `del_attr`.

## Consequences

- POOP runs 70 validators.
- `del msg[name]` on an `Email` message still has no POOP form, because a subscript has none, not because `del` is refused.
- A program can delete a method from its own class, `del C.m`, as in Python.
