# functools-type Specification

## Purpose

`Functools`, the injected class that mirrors Python's `functools` module: its
functions as class-side messages, `partial` and `Placeholder` as attributes,
the decorators, reached by a call or written with `@`, and what each refuses.

## Requirements

### Requirement: Functools is reachable and has no instances
`Functools` SHALL be in scope in every program with no import, SHALL answer
`Functools` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Functools.name().print()`
- **THEN** it prints `Functools`

#### Scenario: Instantiating it
- **WHEN** a program runs `Functools()`
- **THEN** a `TypeError` is raised reading `Functools has no instances — send its functions to the class, as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])`

### Requirement: reduce folds a collection
`Functools.reduce` SHALL take a block, a collection and an optional initial
value, as Python's does.

#### Scenario: Without a start
- **WHEN** a program runs `Functools.reduce(lambda a, b: a * b, [1, 2, 3, 4]).print()`
- **THEN** it prints `24`

#### Scenario: An empty collection without a start
- **WHEN** a program runs `Functools.reduce(lambda a, b: a, [])`
- **THEN** a `TypeError` is raised reading `#reduce of an empty collection needs an initial value`

### Requirement: partial fixes a block's first arguments
`Functools.partial` SHALL be a class whose instances call the block with the
arguments given first, leave a hole at each `Functools.Placeholder`, and keep
`func`, `args` and `keywords` as attributes.

#### Scenario: A placeholder
- **WHEN** a program runs `Functools.partial(lambda a, b: a / b, Functools.Placeholder, 2)(9).print()`
- **THEN** it prints `4.5`

#### Scenario: Its attributes
- **WHEN** a program runs `Functools.partial(lambda a, b: a, 1).args.print()`
- **THEN** it prints `1`

### Requirement: The decorators are reached by a call or by @
`cache`, `lru_cache` and `singledispatch` SHALL take a block and answer a
callable, as Python's do when called, and each SHALL be written with `@` over
a method, binding its receiver (ADR 342).

#### Scenario: A cached recursive block
- **WHEN** a program runs `fib = Functools.cache(lambda n: (n < 2).if_true_if_false(lambda: n, lambda: fib(n - 1) + fib(n - 2)))` and `fib(80).print()`
- **THEN** it prints `23416728348467685`

#### Scenario: Dispatch on a class
- **WHEN** a program runs `d = Functools.singledispatch(lambda x: "something")`, `d.register(int, lambda x: "an int")` and `d(1).print()`
- **THEN** it prints `an int`

#### Scenario: A cache refuses an unhashable argument
- **WHEN** a program runs `Functools.cache(lambda x: x)([1])`
- **THEN** a `TypeError` is raised starting `list cannot be hashed`

### Requirement: The class-body decorators are Python's
`cached_property`, `partialmethod`, `singledispatchmethod`, `total_ordering`,
`wraps` and `update_wrapper` SHALL behave as Python's do on a program's
classes and blocks, and `total_ordering`'s comparisons SHALL answer a POOP
`Boolean`.

#### Scenario: A cached property
- **WHEN** a program defines `@Functools.cached_property def area(self)` that prints `computed` and answers `12`, and reads `c.area` twice, printing each
- **THEN** it prints `computed`, `12` and `12`

#### Scenario: The comparisons filled in
- **WHEN** a program defines class `V` with `__lt__` and `__eq__` under `@Functools.total_ordering` and runs `(V(1) <= V(2)).print()`
- **THEN** it prints `True`

### Requirement: cmp_to_key answers a key
`Functools.cmp_to_key` SHALL answer a block that `key=` takes.

#### Scenario: Sorting by a comparison
- **WHEN** a program runs `[3, 1, 2].sorted(key=Functools.cmp_to_key(lambda a, b: b - a)).print()`
- **THEN** it prints `3 2 1`
