# sched-type Specification

## Purpose

Sched, the injected class mirroring Python's sched module.

## Requirements

### Requirement: Sched is reachable and has no instances
`Sched` SHALL be in scope in every program with no import, SHALL answer
`Sched` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Sched.name().print()`
- **THEN** it prints `Sched`

#### Scenario: Instantiating it
- **WHEN** a program runs `Sched()`
- **THEN** a `TypeError` is raised reading `Sched has no instances — send its names to the class, as in Sched.scheduler()`

### Requirement: A scheduler runs its events in order
A `Sched.scheduler` SHALL call each queued block when its clock reaches the
event's time, events at the same time by priority, lower first.

#### Scenario: Time, then priority
- **WHEN** a program queues `"five-low"` at 5 with priority 2, `"five-high"` at 5 with priority 1 and `"one"` at 1, on a clock it advances itself, and runs the scheduler
- **THEN** the blocks run in the order `one`, `five-high`, `five-low`

#### Scenario: Cancelling an event
- **WHEN** a program cancels an event `enter` answered, then runs the scheduler
- **THEN** that event's block is not called

### Requirement: A wrong kind is refused in POOP's words
A `Sched.scheduler` SHALL refuse a time, a delay or a priority that is not a
number, naming the message.

#### Scenario: A delay that is a string
- **WHEN** a program runs `Sched.scheduler().enter("soon", 1, lambda: 0)`
- **THEN** a `TypeError` is raised reading `#enter's delay must be a number, got a str`

#### Scenario: Cancelling twice
- **WHEN** a program cancels the same event twice
- **THEN** a `ValueError` is raised reading `#cancel's event is not in the queue`
