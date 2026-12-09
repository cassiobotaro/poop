# collections-type Specification

## Purpose

`Counter`, `deque`, `defaultdict`, `OrderedDict`, `namedtuple` and
`ChainMap`, the six names a program imports from Python's `collections`
module, injected into every program: what each builds and answers.

## Requirements

### Requirement: The collections names are injected
Every program SHALL have `Counter`, `deque`, `defaultdict`, `OrderedDict`,
`namedtuple` and `ChainMap` in scope, and SHALL NOT be able to rebind them.

#### Scenario: A name is in scope
- **WHEN** a program runs `deque.name().print()`
- **THEN** it prints `deque`

#### Scenario: A name cannot be rebound
- **WHEN** a program contains `Counter = 1`
- **THEN** validation fails

### Requirement: Counter counts
`Counter` SHALL count the elements of a collection, a mapping or keywords, and
SHALL answer Python's counting messages and multiset operators.

#### Scenario: Most common
- **WHEN** a program runs `Counter("abracadabra").most_common(2).print()`
- **THEN** it prints `('a', 5) ('b', 2)`

#### Scenario: A missing key counts zero
- **WHEN** a program runs `Counter("ab").at("z").print()`
- **THEN** it prints `0`

#### Scenario: Subtraction keeps the positive counts
- **WHEN** a program runs `(Counter(a=3) - Counter(a=1, b=2)).repr().print()`
- **THEN** it prints `Counter({'a': 2})`

#### Scenario: fromkeys is undefined
- **WHEN** a program runs `Counter.fromkeys("ab")`
- **THEN** it raises `NotImplementedError` with `Counter.fromkeys is undefined — use Counter(collection) instead`

### Requirement: deque has two ends and an optional bound
`deque` SHALL answer Python's deque methods, and `maxlen` SHALL be an attribute.

#### Scenario: A bounded deque drops from the other end
- **WHEN** a program runs `d = deque([1, 2, 3], maxlen=3)`, `d.appendleft(0)`, `d.repr().print()` and `d.maxlen.print()`
- **THEN** it prints `deque([0, 1, 2], maxlen=3)` and `3`

#### Scenario: Popping an empty deque
- **WHEN** a program runs `deque().popleft()`
- **THEN** it raises `IndexError` with `deque has no element to remove — it is empty`

### Requirement: defaultdict fills a missing key
A `defaultdict` SHALL answer `at` for a missing key by calling its factory and
storing the answer; `get` and `includes` SHALL NOT call it.

#### Scenario: Grouping
- **WHEN** a program runs `g = defaultdict(list)`, `g.at("a").append(1)` and `g.repr().print()`
- **THEN** it prints `defaultdict(<class 'list'>, {'a': [1]})`

#### Scenario: A factory that is not callable
- **WHEN** a program runs `defaultdict(5)`
- **THEN** it raises `TypeError` with `defaultdict's default_factory must be a class, a block or none, got an int`

### Requirement: OrderedDict moves keys and compares by order
`OrderedDict` SHALL answer `move_to_end` and `popitem(last=...)`, and two of
them SHALL compare equal only in the same order.

#### Scenario: move_to_end
- **WHEN** a program runs `od = OrderedDict(a=1, b=2)`, `od.move_to_end("a")` and `od.repr().print()`
- **THEN** it prints `OrderedDict({'b': 2, 'a': 1})`

#### Scenario: Order-sensitive equality
- **WHEN** a program runs `(OrderedDict(a=1, b=2) == OrderedDict(b=2, a=1)).print()`
- **THEN** it prints `False`

### Requirement: namedtuple builds a tuple class with attribute fields
`namedtuple` SHALL answer a class whose instances are tuples, whose fields are
attributes, and which answers `make`, `replace`, `asdict`, `fields` and
`field_defaults`.

#### Scenario: Reading a field
- **WHEN** a program runs `Point = namedtuple("Point", "x y")` and `Point(1, 2).x.print()`
- **THEN** it prints `1`

#### Scenario: replace
- **WHEN** a program runs `Point(1, 2).replace(y=5).repr().print()`
- **THEN** it prints `Point(x=1, y=5)`

#### Scenario: A field that would hide a message
- **WHEN** a program runs `namedtuple("P", "x count")`
- **THEN** it raises `ValueError` with `Field names cannot hide a message of the named tuple: 'count'`

### Requirement: ChainMap reads every mapping and writes the first
`ChainMap` SHALL look a key up in its mappings in order, write to the first,
and answer `maps` and `parents` as attributes.

#### Scenario: Lookup falls through
- **WHEN** a program runs `ChainMap({"a": 1}, {"a": 2, "b": 3}).at("b").print()`
- **THEN** it prints `3`

#### Scenario: A write reaches the first mapping
- **WHEN** a program runs `first = {}`, `ChainMap(first, {"b": 3}).at_put("b", 9)` and `first.print()`
- **THEN** it prints `{'b': 9}`
