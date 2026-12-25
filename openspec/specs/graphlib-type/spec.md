# graphlib-type Specification

## Purpose

`Graphlib`, the injected class that mirrors Python's `graphlib` module: its
`TopologicalSorter` type and `CycleError`, what each answers and what each
refuses.

## Requirements

### Requirement: Graphlib is reachable and has no instances
`Graphlib` SHALL be in scope in every program with no import, SHALL answer
`Graphlib` to `name()`, SHALL refuse to be instantiated, and SHALL hold
`TopologicalSorter` and `CycleError` as attributes.

#### Scenario: Its name
- **WHEN** a program runs `Graphlib.name().print()`
- **THEN** it prints `Graphlib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Graphlib()`
- **THEN** a `TypeError` is raised reading `Graphlib has no instances — send its names to the class, as in Graphlib.TopologicalSorter({"b": ["a"]})`

#### Scenario: Shadowing it
- **WHEN** a program contains `Graphlib = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: TopologicalSorter sorts a graph of POOP objects
`Graphlib.TopologicalSorter` SHALL build a sorter from an optional `dict` of
predecessors and SHALL answer every public method of Python's
`TopologicalSorter` as a message, with the nodes the program gave.

#### Scenario: A static order
- **WHEN** a program runs `list(Graphlib.TopologicalSorter({"test": ["build"], "deploy": ["test"]}).static_order()).repr().print()`
- **THEN** it prints `['build', 'test', 'deploy']`

#### Scenario: Step by step
- **WHEN** a program runs `ts = Graphlib.TopologicalSorter()`, `ts.add("b", "a")`, `ts.prepare()`, `ts.get_ready().repr().print()`
- **THEN** it prints `('a',)`

#### Scenario: The walk is an iterator
- **WHEN** a program runs `Graphlib.TopologicalSorter().static_order().print()`
- **THEN** it prints `<static_order>`

### Requirement: A cycle is a CycleError naming the cycle
A graph with a cycle SHALL raise `Graphlib.CycleError`, a `ValueError`, whose
message names the cycle and whose `args` hold Python's two arguments, the
sentence and the cycle.

#### Scenario: A cycle
- **WHEN** a program runs `Graphlib.TopologicalSorter({"a": ["b"], "b": ["a"]}).prepare()`
- **THEN** a `CycleError` is raised reading `nodes are in a cycle: ['a', 'b', 'a']`

#### Scenario: The cycle itself
- **WHEN** a handler of that error runs `e.args.at(1).repr().print()`
- **THEN** it prints `['a', 'b', 'a']`

### Requirement: A refusal names the methods as messages
`TopologicalSorter` SHALL keep `graphlib`'s sentences with each method named
as a POOP message.

#### Scenario: Before prepare
- **WHEN** a program runs `Graphlib.TopologicalSorter().get_ready()`
- **THEN** a `ValueError` is raised reading `#prepare must be sent first`

#### Scenario: A graph that is not a dict
- **WHEN** a program runs `Graphlib.TopologicalSorter([1])`
- **THEN** a `TypeError` is raised reading `#TopologicalSorter's graph must be a dict, got a list`
