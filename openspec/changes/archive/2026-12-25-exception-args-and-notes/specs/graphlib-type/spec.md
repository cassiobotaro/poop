## MODIFIED Requirements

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
