## MODIFIED Requirements

### Requirement: defaultdict fills a missing key
A `defaultdict` SHALL answer `at` for a missing key by calling its factory and
storing the answer; `get` and `includes` SHALL NOT call it.

#### Scenario: Grouping
- **WHEN** a program runs `g = defaultdict(list)`, `g.at("a").append(1)` and `g.repr().print()`
- **THEN** it prints `defaultdict(<class 'list'>, {'a': [1]})`

#### Scenario: A factory that is not callable
- **WHEN** a program runs `defaultdict(5)`
- **THEN** it raises `TypeError` with `defaultdict's default_factory must be a class, a block or none, got an int`
