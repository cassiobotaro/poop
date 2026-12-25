# module-loading Specification

## Purpose
When the module behind an injected name is loaded, and what a program sees of it.

## Requirements

### Requirement: A program loads the mirrored modules it names
`poop` SHALL load the module behind an injected name only for a program that
names it, and SHALL load it before the program's first line runs.

#### Scenario: A program that names none
- **WHEN** `[1, 2].map(lambda x: x + 1).print()` runs in a new process
- **THEN** none of `asyncio`, `sqlite3`, `ssl`, `email` and `logging` is loaded

#### Scenario: A name sent to only when the interpreter exits
- **WHEN** a program runs `Atexit.register(lambda: Concurrent.futures.ThreadPoolExecutor.name().print())`
- **THEN** stdout is `ThreadPoolExecutor`

### Requirement: A caught exception answers its mirror whichever modules are loaded
`kind()` SHALL answer the mirror of a caught exception's class though the
program names no module that carries it.

#### Scenario: An exception of a module the program does not name
- **WHEN** a program that names `Gzip` and not `Zlib` catches the `zlib.error` that `Gzip.decompress` raises
- **THEN** `e.kind().name().print()` prints `error`

#### Scenario: Io's BlockingIOError
- **WHEN** a program runs `Io.BlockingIOError.is_identical(BlockingIOError).print()`
- **THEN** it prints `True`
