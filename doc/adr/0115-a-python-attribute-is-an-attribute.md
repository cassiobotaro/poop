# 115. A Python attribute is an attribute

Date: 2026-12-08

## Status

Accepted

Amends [39. Substitutes mirror the full builtin signature; accessors are methods](0039-substitutes-mirror-the-full-builtin-signature-accessors-are-methods.md)

Amends [94. Math is an injected class mirroring the math module](0094-math-is-an-injected-class-mirroring-the-math-module.md)

Amends [96. Statistics is an injected class mirroring the statistics module](0096-statistics-is-an-injected-class-mirroring-the-statistics-module.md)

Amends [98. Fraction is the fractions type](0098-fraction-is-the-fractions-type.md)

Amends [99. Re is an injected class mirroring the re module](0099-re-is-an-injected-class-mirroring-the-re-module.md)

Amends [102. String is an injected class mirroring the string module](0102-string-is-an-injected-class-mirroring-the-string-module.md)

Amends [103. Enum is injected as the six names a program imports from it](0103-enum-is-injected-as-the-six-names-a-program-imports-from-it.md)

Amends [104. Textwrap is an injected class mirroring the textwrap module](0104-textwrap-is-an-injected-class-mirroring-the-textwrap-module.md)

## Context

ADR 39 turned Python's numeric accessors into messages: `real`, `imag`, `numerator`, `denominator` and `range`'s `start`, `stop` and `step` had been `@property` getters, so `(5).numerator()`, the spelling their neighbours `Int.conjugate()` and `Slice.start()` used, failed with `'int' object is not callable`. It made them methods, and `tests/test_cloak.py` refused a public `@property` on every wrapper.

ADR 94 then made a module's constants attributes (`Math.pi`), because a module's constants are attributes in Python, and kept every other accessor a message. The module mirrors that followed applied both rules: `Statistics.NormalDist(100, 15).mean()`, `fit.slope()` on a `LinearRegression`, `m.pos()` and `p.flags()` on `Re`'s `Match` and `Pattern`, `t.template()` on `String.Template`, `Fraction(3, 4).numerator()`, `Color.RED.name()` and `.value()` on an enum member, and `w.width()` on a `TextWrapper`, whose settings ADR 104 also fixed at creation. `Decimal.Context`'s settings were already the exception (ADR 97), read and assigned as in Python.

The collections mirror raised the question again for a named tuple's fields. The project owner answered that what is an attribute in Python is an attribute in POOP too, as the constants are, and asked for every type to follow that rule, including the ones ADR 39 changed.

## Decision

We will spell a data attribute or a property of the Python object a POOP type mirrors as an attribute, and keep every Python method a message.

- The attribute is a `@property` on the POOP class, or a plain value on the class for a class attribute (`String.Template.delimiter`, `Math.pi`). It answers a POOP value, as a message does.
- It is read-only where Python's is: `range(3).start = 1` answers `range computes #start — it cannot be assigned; change the state it is computed from`. It is assignable where Python assigns it: `Decimal.Context`'s settings (ADR 97) and `TextWrapper`'s settings, where `w.width = 40` validates the value as the constructor does and replaces ADR 104's settings fixed at creation.
- The types this changes today are `int`, `bool`, `float`, `complex`, `Fraction` and `Decimal` (`real`, `imag`, and `numerator` / `denominator` where Python has them), `range` and `slice` (`start`, `stop`, `step`), `memoryview.readonly`, the three dict views' `mapping`, `NormalDist`'s `mean`, `median`, `mode`, `stdev` and `variance`, `LinearRegression`'s `slope` and `intercept`, `Pattern`'s `pattern`, `flags`, `groups` and `groupindex`, `Match`'s `pos`, `endpos`, `lastindex`, `lastgroup`, `re` and `string`, `Template`'s `template`, an enum member's `name` and `value`, and `TextWrapper`'s twelve settings.
- `object`'s own messages keep their spelling on every receiver. They are the substitutes for banned builtins, so `memoryview(b"").format("")` stays the `format()` builtin, where CPython's `memoryview.format` is an attribute. A class's `name()` on the class side is likewise not an enum member's `name`.
- `tests/test_python_attributes.py` compares each mirrored type with a native instance of what it mirrors: a name Python answers with a non-callable value must not be a message, and a Python method must be one. It replaces `test_no_public_member_is_a_property` in `tests/test_cloak.py`.

The rest of ADR 39, a substitute mirroring the full signature of the builtin it replaces, stands.

## Consequences

- **Breaking:** a program that calls one of these attributes as a message is refused, because its value is not a block: `range(3).start()` answers `TypeError: an int cannot be called — it is not a block`. The bare read, which used to answer a block, now answers the value.
- A program reads a field as Python spells it, so the Python documentation of a mirrored type applies to POOP without translating attributes into messages.
- An attribute read is the one operation on a value that is not written as a message send. The other operations still are.
- A module mirror added later, and the ones in progress (`pathlib`, `datetime`, `collections`, `csv`, `uuid`, `hashlib`), follows this rule, and the structural test checks the types listed in it.
