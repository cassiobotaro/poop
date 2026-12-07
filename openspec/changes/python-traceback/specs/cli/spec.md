# Spec Delta

## REMOVED Requirements

### Requirement: The run-time report lists the exception chain
**Reason**: Replaced by *A run-time failure is reported as CPython's traceback*, which lays the chain out in CPython's order with each link's frames.
**Migration**: Read the chain above the final exception, separated by CPython's sentences, instead of the `caused by` / `while handling` lines under it.

## ADDED Requirements

### Requirement: A run-time failure is reported as CPython's traceback
When a program fails at run time, the report on stderr SHALL be laid out as
CPython's traceback: `Traceback (most recent call last):`, one entry per frame
of the program, outermost first, each `  File "<file>", line <n>, in <name>`
with the source line and CPython's underline, then `<Kind>: <message>`. Only
frames that run in the program's namespace SHALL be listed, and a block's
frame SHALL be named `<block>`. The exit code SHALL be 4.

#### Scenario: A failure two sends deep
- **WHEN** `poop prog.py 2>err` runs on a program whose line 5 runs `A().go()`, where `go` on line 3 answers `1 / 0`
- **THEN** `err` reads `Traceback (most recent call last):`, `  File "prog.py", line 5, in <module>`, `    A().go()`, `    ~~~~~~^^`, `  File "prog.py", line 3, in go`, `    return 1 / 0`, `           ~~^~~`, `ZeroDivisionError: division by zero`, and the exit code is 4

#### Scenario: A block's frame
- **WHEN** `poop prog.py 2>err` runs on `[1].do(lambda x: x / 0)`
- **THEN** `err` holds `  File "prog.py", line 1, in <block>` after the `<module>` entry, and no line holds `<lambda>`

#### Scenario: Recursion is counted, not printed
- **WHEN** a method recurses through a block until the interpreter's budget is spent
- **THEN** its method frame and its block frame are each shown three times, followed by `  [Previous 2 frames repeated N more times]`, and the report ends in `RecursionError: this recursion went too deep`, followed by the hint

#### Scenario: Other errors keep their report
- **WHEN** `poop prog.py 2>err` runs on a program a validator refuses
- **THEN** `err` begins with `poop: ` and holds no `Traceback` line

### Requirement: The traceback lays out the chain as CPython does
A chained exception SHALL come before the one it leads to, with its own
frames, followed by `The above exception was the direct cause of the
following exception:` for an explicit cause or `During handling of the above
exception, another exception occurred:` for a context that was not
suppressed. A suppressed link SHALL end the chain.

#### Scenario: An exception raised inside a handler
- **WHEN** `poop prog.py 2>err` runs on `Try(lambda: 1 / 0).except_(ZeroDivisionError, lambda e: KeyError.raise_("outer")).run()`
- **THEN** `err` holds `ZeroDivisionError: division by zero`, then a blank line, `During handling of the above exception, another exception occurred:` and a blank line, then a traceback ending in `KeyError: outer`

#### Scenario: An explicit cause
- **WHEN** the handler in the same program runs `KeyError("outer").raise_from(e)` instead
- **THEN** the sentence between the two tracebacks is `The above exception was the direct cause of the following exception:`

#### Scenario: A suppressed context
- **WHEN** the handler in the same program runs `KeyError("outer").raise_from(None)` instead
- **THEN** `err` holds one traceback, ending in `KeyError: outer`

#### Scenario: An error POOP composed
- **WHEN** `poop prog.py 2>err` runs on `[1].at(5)`
- **THEN** `err` holds one traceback, ending in `IndexError: list has no element at 5 — it has 1 element`, with no link naming CPython's own exception
