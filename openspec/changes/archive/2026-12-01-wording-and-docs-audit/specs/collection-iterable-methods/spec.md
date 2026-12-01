# Spec Delta

## ADDED Requirements

### Requirement: A mutation during a walk is refused in POOP's words by every message that walks
`all`, `any`, `find`, `reduce`, `min` and `max` SHALL refuse a collection that
is changed while they walk it with the sentence `do` answers, naming the
collection.

#### Scenario: all over a dict that grows
- **WHEN** a program runs `d = {1: 2, 2: 3}` and then `d.all(lambda k: [d.at_put(k + 10, 0), True].at(1))`
- **THEN** a `RuntimeError` is raised reading `dict changed while it was being iterated — finish the iteration before adding or removing elements`

#### Scenario: any and find
- **WHEN** the same dict is sent `any(lambda k: [d.at_put(k + 10, 0), False].at(1))` or `find(lambda k: [d.at_put(k + 10, 0), False].at(1))`
- **THEN** each raises a `RuntimeError` reading `dict changed while it was being iterated — finish the iteration before adding or removing elements`

#### Scenario: reduce
- **WHEN** the same dict is sent `reduce(0, lambda a, k: d.at_put(k + 10, 0))`
- **THEN** a `RuntimeError` is raised reading `dict changed while it was being iterated — finish the iteration before adding or removing elements`

#### Scenario: min and max with a key block
- **WHEN** the same dict is sent `min(key=lambda k: [d.at_put(k + 10, 0), k].at(1))` or `max(key=lambda k: [d.at_put(k + 10, 0), k].at(1))`
- **THEN** each raises a `RuntimeError` reading `dict changed while it was being iterated — finish the iteration before adding or removing elements`

#### Scenario: A set
- **WHEN** a program runs `s = {1, 2}` and then `s.reduce(0, lambda a, k: s.add(k + 10))`
- **THEN** a `RuntimeError` is raised reading `set changed while it was being iterated — finish the iteration before adding or removing elements`

#### Scenario: A view is named as do names it
- **WHEN** a program runs `d = {1: 2, 2: 3}` and then `d.keys().all(lambda k: [d.at_put(k + 10, 0), True].at(1))`
- **THEN** a `RuntimeError` is raised reading `dict_keys changed while it was being iterated — finish the iteration before adding or removing elements`
