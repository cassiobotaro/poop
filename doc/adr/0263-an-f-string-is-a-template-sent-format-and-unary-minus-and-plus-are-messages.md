# 263. An f-string is a template sent `format`, and unary minus and plus are messages

Date: 2026-12-13

## Status

Accepted

Amends [22. `Str.format` is the only template surface](0022-str-format-is-the-only-template-surface.md)

Amends [27. Binary operators stay, unary ones go; chained comparison is allowed on ergonomics](0027-binary-operators-stay-unary-ones-go-chained-comparison-is-allowed-on-ergonomics.md)

Amends [123. Operator is an injected class mirroring the operator module](0123-operator-is-an-injected-class-mirroring-the-operator-module.md)

Amended by [287. A program's protocol methods answer the messages Python's builtins stand for](0287-a-program-s-protocol-methods-answer-the-messages-python-s-builtins-stand-for.md)

Amended by [299. An f-string formats each field before it evaluates the next](0299-an-f-string-formats-each-field-before-it-evaluates-the-next.md)

## Context

ADR 22 refused f-strings because `{...}` hides its message sends inside a literal. ADR 27 refused `-x` on anything but a number literal and `+x` everywhere, because each has a named message and no ergonomic gain in prefix form.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. An f-string, `-x` and `+x` are neither, and each has a message that says the same thing: `Str.format` fills a template field by field as an f-string does, and `negated` answers `-x`. `+x` had no message; ADR 123 made `Operator.pos` answer it for numbers only.

A t-string answers a `string.templatelib.Template`, whose interpolations hold the raw values, and ADR 102 leaves `string.templatelib` unmirrored.

## Decision

- A transformer rewrites an f-string into a template sent `format`: `f"Hi {name!r:>{w}}"` runs as `"Hi {!r:>{}}".format(name, w)`. Literal braces are doubled, a conversion and a spec are kept, a nested spec's values follow its field's, which is the order `{}` numbers in, and `{x=}` is the literal and `!r` field Python's parser already builds.
- A transformer rewrites `-x` into `x.negated()` and `+x` into `x.positive()`. A negative number literal stays a literal, so the literal transformers still fold `-5`. `not x` and `~x` are left as they were.
- `positive` is a new message on `int`, `bool`, `float`, `complex`, `Fraction`, `Decimal`, `TimeDelta`, `Counter` and `NormalDist`, answering what `+x` answers in Python; `Counter` also gains `negated`. `Operator.pos(a)` sends `positive`, as `Operator.neg(a)` sends `negated`.
- A program's class that defines `__neg__` or `__pos__` and no `negated` or `positive` is given that message, which calls the slot, as one that defines `__len__` is given `len`.
- `no_unary_minus` and `no_unary_plus` are removed. `no_fstring` refuses only t-strings.

## Consequences

- A Python program's f-strings and unary operators run unchanged, through message sends a program can also write.
- A value that has no `negated` or `positive` refuses `-x` or `+x` with `does not understand #negated`, as any send it does not understand.
- `positive` is a POOP name; Python has only the slot `__pos__`.
- POOP runs 68 validators.
