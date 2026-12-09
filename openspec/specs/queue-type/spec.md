# queue-type Specification

## Purpose

Queue, the injected class mirroring Python's queue module, whose queues never wait.

## Requirements

### Requirement: Queue is reachable and has no instances
`Queue` SHALL be in scope in every program with no import, SHALL answer
`Queue` to `name()`, SHALL hold `queue.__all__`, and SHALL refuse to be
instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Queue()`
- **THEN** a `TypeError` is raised reading `Queue has no instances — build one of its queues, as in Queue.Queue()`

### Requirement: Each queue hands out in its order
`Queue.Queue` SHALL hand out first in first out, `Queue.LifoQueue` last in
first out, and `Queue.PriorityQueue` smallest first.

#### Scenario: Priorities
- **WHEN** a program puts `3`, `1` and `2` in a `Queue.PriorityQueue()` and gets three times
- **THEN** it gets `1`, `2` and `3`

### Requirement: No message waits
`get` on an empty queue SHALL raise `Queue.Empty` at once and `put` on a full
queue SHALL raise `Queue.Full` at once, whatever `block` and `timeout` say,
and `join` with a task undone SHALL be refused.

#### Scenario: An empty get with a timeout
- **WHEN** a program runs `Queue.Queue().get(True, 5)`
- **THEN** `Queue.Empty` is raised at once

#### Scenario: A join with a task undone
- **WHEN** a program puts one item in a `Queue.Queue()` and sends it `join()`
- **THEN** a `RuntimeError` is raised reading `#join would wait forever: 1 item has no task_done, and no other thread can send it`
