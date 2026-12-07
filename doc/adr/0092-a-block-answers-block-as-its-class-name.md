# 92. A block answers block as its class name

Date: 2026-12-07

## Status

Accepted

Amends [14. Wrappers are mangled and cloaked as builtins](0014-wrappers-are-mangled-and-cloaked-as-builtins.md)

## Context

ADR 14 cloaks every wrapper as the builtin it stands for, and lists the non-builtin wrappers with it: `Block` answers `function`, CPython's class for a lambda. A block also prints as `<block>` (ADR 10), and its own refusals name it a block: `block expects 1 argument, got 2` (ADR 45), `#map expects a block`, `an int cannot be called — it is not a block`. So a program met three names for one object. `(lambda: 1).class_name()` answered `function`, `print` showed `<block>`, and `(lambda: 1).foo()` was refused as `function does not understand #foo`.

`function` is not a name a program can use. It is no builtin, `no_free_functions` refuses a free `def`, and no POOP sentence offers a function to write. The documentation calls the object a block throughout (ADR 28, ADR 41, `README.md`, `MIGRATION.md`).

The alternative was to keep `function` and print a block as `<function>`, which would agree with CPython. It would also make every refusal that says "block" disagree with the class name, and those are the sentences a program reads most.

## Decision

We will cloak `Block` and `_MethodBlock` as `block`. A block literal and a method read off an object without a call answer `block` to `class_name()`, a refusal names `block` (`block does not understand #foo`), and the class reads `<class 'block'>`.

The rest of ADR 14 stands.

## Consequences

- One name for a block wherever a program reads one.
- A refusal of a block's own message names `block.while_true()` where it named `function.while_true()`.
- A refusal that names an argument by its class names `block` too: `"abc".split(lambda: 1)` answers `#split expects a str, got a block`.
