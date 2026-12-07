# heapq-type Specification

## Purpose

`Heapq`, the injected class that mirrors Python's `heapq` module: its
functions as class-side messages, the `list` they change in place, what each
answers and what each refuses.

## Requirements

### Requirement: Heapq is reachable and has no instances
`Heapq` SHALL be in scope in every program with no import, SHALL answer
`Heapq` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Heapq.name().print()`
- **THEN** it prints `Heapq`

#### Scenario: Instantiating it
- **WHEN** a program runs `Heapq()`
- **THEN** a `TypeError` is raised reading `Heapq has no instances — send its functions to the class, as in Heapq.nsmallest(2, [3, 1, 2])`

#### Scenario: Shadowing it
- **WHEN** a program contains `Heapq = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every heapq function is a message of Heapq
`Heapq` SHALL answer every name in Python 3.15's `heapq.__all__` as a message
under the same name and parameters, answering what `heapq` answers as a POOP
value.

#### Scenario: Pushing and popping
- **WHEN** a program runs `heap = []`, `Heapq.heappush(heap, 3)`, `Heapq.heappush(heap, 1)`, `Heapq.heappush(heap, 2)` and `Heapq.heappop(heap).print()`
- **THEN** it prints `1`

#### Scenario: A max-heap
- **WHEN** a program runs `heap = [3, 1, 4, 1, 5]`, `Heapq.heapify_max(heap)` and `Heapq.heappop_max(heap).print()`
- **THEN** it prints `5`

#### Scenario: The smallest elements by a key
- **WHEN** a program runs `Heapq.nsmallest(2, ["ccc", "a", "bb"], key=lambda s: s.len()).print()`
- **THEN** it prints `a bb`

#### Scenario: Merging sorted collections
- **WHEN** a program runs `list(Heapq.merge([1, 4], (2, 3), range(5, 7))).print()`
- **THEN** it prints `1 2 3 4 5 6`

#### Scenario: Merging in reverse
- **WHEN** a program runs `list(Heapq.merge([4, 1], [3, 2], reverse=True)).print()`
- **THEN** it prints `4 3 2 1`

### Requirement: The heap is the program's own list, changed in place
The heap functions SHALL change the `list` they are sent, so the program sees
every change on its own `list`.

#### Scenario: heapify reorders the list
- **WHEN** a program runs `xs = [5, 3, 1]`, `Heapq.heapify(xs)` and `xs.at(0).print()`
- **THEN** it prints `1`

#### Scenario: heappush answers None
- **WHEN** a program runs `Heapq.heappush([], 1).print()`
- **THEN** it prints `None`

### Requirement: A wrong argument is refused
A wrong kind of argument SHALL be refused as a `TypeError` in POOP's words; an
empty heap SHALL raise `heapq`'s own `IndexError`.

#### Scenario: A heap that is not a list
- **WHEN** a program runs `Heapq.heappush((1, 2), 3)`
- **THEN** a `TypeError` is raised reading `#heappush expects a list, got a tuple`

#### Scenario: An empty heap
- **WHEN** a program runs `Heapq.heappop([])`
- **THEN** an `IndexError` is raised reading `index out of range`

#### Scenario: A count that is not an int
- **WHEN** a program runs `Heapq.nlargest(1.5, [1, 2])`
- **THEN** a `TypeError` is raised reading `#nlargest's n must be an int, got a float`

#### Scenario: A key that is not a block
- **WHEN** a program runs `Heapq.nlargest(1, [1, 2], key=3)`
- **THEN** a `TypeError` is raised starting `#nlargest's key must be a block, got an int`

#### Scenario: Elements that do not order
- **WHEN** a program runs `Heapq.heapify([1, "a"])`
- **THEN** a `TypeError` is raised reading `int does not understand #< with a str`
