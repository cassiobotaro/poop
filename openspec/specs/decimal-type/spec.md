# decimal-type Specification

## Purpose

`Decimal`, the injected class that is Python's `decimal.Decimal` and carries
the rest of the `decimal` module on its class side: how a value is built, what
it answers, how it mixes with the other numbers, contexts and signals.

## Requirements

### Requirement: Decimal is reachable and builds values
`Decimal` SHALL be in scope in every program with no import, SHALL answer
`Decimal` to `name()` and to `class_name()` of a value, and
`Decimal(value, context)` SHALL build from a `str`, an `int`, a `bool`, a
`float`, a `(sign, digits, exponent)` tuple or a `Decimal`, as Python does.

#### Scenario: From text
- **WHEN** a program runs `Decimal("1.10").print()`
- **THEN** it prints `1.10`

#### Scenario: Its repr
- **WHEN** a program runs `Decimal("1.10").repr().print()`
- **THEN** it prints `Decimal('1.10')`

#### Scenario: Invalid text
- **WHEN** a program runs `Decimal("abc")`
- **THEN** an `InvalidOperation` is raised reading `'abc' is not a valid Decimal`, caught by `except_(Decimal.InvalidOperation, …)`

#### Scenario: Shadowing it
- **WHEN** a program contains `Decimal = 1`
- **THEN** validation fails as it does for `Try = 1`

### Requirement: Operators follow CPython's decimal
A `Decimal` SHALL combine with a `Decimal`, an `int` or a `bool` under `+`,
`-`, `*`, `/`, `//`, `%` and `**` on either side and answer a `Decimal`;
combined with a `float` it SHALL raise a `TypeError`. It SHALL compare and
test equal across `int`, `bool`, `float` and `Decimal` as CPython does.

#### Scenario: Mixed with an int
- **WHEN** a program runs `(1 + Decimal("1.10")).print()`
- **THEN** it prints `2.10`

#### Scenario: Mixed with a float
- **WHEN** a program runs `Decimal("1.1") + 1.5`
- **THEN** a `TypeError` is raised

#### Scenario: Equal to a float
- **WHEN** a program runs `(0.5 == Decimal("0.5")).print()`
- **THEN** it prints `True`

### Requirement: A value answers Python's Decimal methods
A value SHALL answer every public method of Python's `Decimal` as a message,
under its name and with its parameters, plus `abs`, `round`, `divmod`, `pow`,
`floor`, `ceil`, `trunc` and `negated`; `int(d)`, `float(d)` and
`format` SHALL accept one.

#### Scenario: quantize with a rounding
- **WHEN** a program runs `Decimal("2.665").quantize(Decimal("0.01"), rounding=Decimal.ROUND_HALF_UP).print()`
- **THEN** it prints `2.67`

#### Scenario: A rounding that is not a constant
- **WHEN** a program runs `Decimal("1").quantize(1, rounding="UP")`
- **THEN** a `TypeError` is raised reading `rounding must be one of Decimal's ROUND_ constants, as in Decimal.ROUND_HALF_UP`

### Requirement: The module's names are on the class
`Decimal` SHALL hold `decimal`'s constants as attributes and answer
`getcontext`, `setcontext`, `localcontext` and `IEEEContext`, and hold
`Context`, `DefaultContext`, `BasicContext`, `ExtendedContext` and the fourteen
signals.

#### Scenario: A rounding constant
- **WHEN** a program runs `Decimal.ROUND_HALF_UP.print()`
- **THEN** it prints `ROUND_HALF_UP`

### Requirement: A context's settings are attributes
A `Context`'s `prec`, `rounding`, `Emin`, `Emax`, `capitals` and `clamp`
SHALL be read and assigned as attributes, refusing a value of the wrong kind
in POOP's words and one out of range in CPython's; its methods SHALL be
messages.

#### Scenario: Setting the precision
- **WHEN** a program runs `Decimal.getcontext().prec = 6` and then `(Decimal(1) / 7).print()`
- **THEN** it prints `0.142857`

#### Scenario: A local context
- **WHEN** a program runs `With(lambda: Decimal.localcontext(prec=3)).do(lambda c: (Decimal(1) / 7).print())`
- **THEN** it prints `0.143`, and the thread's context is unchanged afterwards

### Requirement: Signals are mirrored exceptions
Each `decimal` signal SHALL be raised as a mirror reached under `Decimal`,
caught by its own class and by its Python parents, with a sentence that says
what happened.

#### Scenario: Division by zero
- **WHEN** a program runs `Try(lambda: Decimal(1) / 0).except_(ZeroDivisionError, lambda e: e.print()).run()`
- **THEN** it prints `DivisionByZero: division by zero`

#### Scenario: An armed trap
- **WHEN** a program runs `Decimal.getcontext().traps.at_put(Decimal.Inexact, True)` and then `Decimal(1) / 3`
- **THEN** an `Inexact` is raised reading `the result was rounded and is inexact`
