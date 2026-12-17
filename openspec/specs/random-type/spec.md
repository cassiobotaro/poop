# random-type Specification

## Purpose

`Random`, the injected class that mirrors Python's `random` module: its
functions as class-side messages, the generator they share, what each answers
and what each refuses.

## Requirements

### Requirement: Random is reachable and has no instances
`Random` SHALL be in scope in every program with no import, SHALL answer
`Random` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Random.name().print()`
- **THEN** it prints `Random`

#### Scenario: Instantiating it
- **WHEN** a program runs `Random(42)`
- **THEN** a `TypeError` is raised reading `Random has no instances — send its functions to the class, as in Random.randint(1, 6), or make a generator with Random.Random(42)`

#### Scenario: Shadowing it
- **WHEN** a program contains `Random = 1`
- **THEN** validation fails as it does for `Try = 1`

### Requirement: Random.Random and Random.SystemRandom are generators a program holds
`Random.Random(seed)` SHALL answer a generator with its own state that answers
every function of `random` as a message, drawing what Python's `random.Random`
draws from the same seed. `Random.SystemRandom()` SHALL answer a generator over
the operating system's source, whose `getstate` and `setstate` raise
`NotImplementedError`, as Python's do.

#### Scenario: Two generators from one seed
- **WHEN** a program prints `Random.Random(1).random() == Random.Random(1).random()`
- **THEN** it prints `True`

#### Scenario: A system generator has no state
- **WHEN** a program runs `Try(lambda: Random.SystemRandom().getstate()).except_(NotImplementedError, lambda e: e.message().print()).run()`
- **THEN** it prints `System entropy source does not have state.`

### Requirement: Every random function is a message of Random
`Random` SHALL answer every documented function of Python 3.15's `random`
module under the same name and parameters, and SHALL answer the value `random`
answers, as a POOP value.

#### Scenario: A float in [0, 1)
- **WHEN** a program runs `Random.random().class_name().print()`
- **THEN** it prints `float`

#### Scenario: A die roll
- **WHEN** a program runs `Random.randint(1, 6)`
- **THEN** the answer is an `int` between 1 and 6 inclusive

#### Scenario: Random bytes
- **WHEN** a program runs `Random.randbytes(4).len().print()`
- **THEN** it prints `4`

#### Scenario: A distribution with defaults
- **WHEN** a program runs `Random.gauss().class_name().print()`
- **THEN** it prints `float`

### Requirement: Seeding makes draws repeatable without touching Python's generator
`Random.seed(a)` SHALL reseed one generator private to POOP, so the same seed
SHALL answer the same draws, and Python's own `random` module state SHALL be
left unchanged.

#### Scenario: The same seed, the same draws
- **WHEN** a program runs `Random.seed(42)`, draws `Random.randint(1, 100)` three times, seeds 42 again and draws three more
- **THEN** both sets of three are equal

#### Scenario: getstate and setstate round-trip
- **WHEN** a program saves `s = Random.getstate()`, draws `a = Random.random()`, runs `Random.setstate(s)` and draws `b = Random.random()`
- **THEN** `a == b`

#### Scenario: A seed of the wrong kind
- **WHEN** a program runs `Random.seed([1])`
- **THEN** a `TypeError` is raised reading `#seed expects none, an int, a float, a str, a bytes or a bytearray, got a list`

### Requirement: Drawing from a sequence answers its elements
`choice`, `choices` and `sample` SHALL take a `list`, `tuple`, `str`, `bytes`,
`bytearray` or `range`. An element drawn from a `list` or `tuple` SHALL be the
held element itself; one drawn from the others SHALL be the POOP value of the
native element. `choices` and `sample` SHALL answer a `list`.

#### Scenario: choice answers the element held
- **WHEN** a program holds `box = [1]` and runs `Random.choice([box]).is_identical(box).print()`
- **THEN** it prints `True`

#### Scenario: choice over a str
- **WHEN** a program runs `Random.choice("a").print()`
- **THEN** it prints `a`

#### Scenario: sample over a range
- **WHEN** a program runs `Random.sample(range(10), 3).len().print()`
- **THEN** it prints `3`

#### Scenario: choices with weights
- **WHEN** a program runs `Random.choices(["a", "b"], [0, 1], k=3).print()`
- **THEN** it prints `b b b`

#### Scenario: A set is not a sequence
- **WHEN** a program runs `Random.choice({1, 2})`
- **THEN** a `TypeError` is raised reading `#choice expects a sequence, got a set`

#### Scenario: An empty sequence
- **WHEN** a program runs `Random.choice([])`
- **THEN** an `IndexError` is raised reading `Cannot choose from an empty sequence`

### Requirement: shuffle reorders a list in place
`Random.shuffle(xs)` SHALL reorder a `list` or a `bytearray` in place and
answer `none`, and SHALL refuse any other value.

#### Scenario: Shuffling keeps the elements
- **WHEN** a program runs `xs = [1, 2, 3]`, `Random.shuffle(xs)` and `xs.sorted().print()`
- **THEN** it prints `1 2 3`

#### Scenario: shuffle answers none
- **WHEN** a program runs `Random.shuffle([1, 2]).print()`
- **THEN** it prints `None`

#### Scenario: A tuple cannot be shuffled
- **WHEN** a program runs `Random.shuffle((1, 2))`
- **THEN** a `TypeError` is raised reading `#shuffle expects a list or a bytearray, got a tuple`

### Requirement: Refusals are worded in POOP or in random's sentence
A wrong kind of argument SHALL be refused in POOP's words. A wrong value SHALL
raise the mirror of `random`'s exception with `random`'s sentence, except a
sentence that spells a call, which SHALL be worded by POOP.

#### Scenario: A float where an int is needed
- **WHEN** a program runs `Random.randint(1.5, 6)`
- **THEN** a `TypeError` is raised reading `#randint's a must be an int, got a float`

#### Scenario: An empty range in randint
- **WHEN** a program runs `Random.randint(5, 4)`
- **THEN** a `ValueError` is raised reading `#randint's range is empty: 5 to 4`

#### Scenario: A zero step in randrange
- **WHEN** a program runs `Random.randrange(0, 10, 0)`
- **THEN** a `ValueError` is raised reading `#randrange's step must not be zero`

#### Scenario: A sample larger than the population
- **WHEN** a program runs `Random.sample([1, 2], 3)`
- **THEN** a `ValueError` is raised reading `Sample larger than population or is negative`
