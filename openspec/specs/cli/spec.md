# cli Specification

## Purpose
What the `poop` command reads, where its output and its diagnostics go,
and how it exits, so a shell script, an editor or CI can drive it.

## Requirements

### Requirement: Non-tty standard input runs as a program
When standard input is not a terminal and no file is given, or when the
file argument is `-`, `poop` SHALL read standard input as a source file and
run it, writing no banner and no prompt.

#### Scenario: A piped program
- **WHEN** `printf '"x".print()\n' | poop` runs
- **THEN** stdout is exactly `x` followed by a newline, stderr is empty and the exit code is 0

#### Scenario: An explicit dash
- **WHEN** `poop - < prog.py` runs
- **THEN** it behaves as `poop prog.py` does

#### Scenario: An interactive terminal gets the REPL
- **WHEN** `poop` runs with a terminal on standard input
- **THEN** the banner `POOP 💩  — Python infected by Smalltalk. Ctrl+D to exit.` and the `>>> ` prompt appear

### Requirement: A mode flag needs a file
`--validators-only` and `--transformers-only` SHALL refuse to run without a
source, rather than starting the REPL.

#### Scenario: Flag with no file on a terminal
- **WHEN** `poop --validators-only` runs with a terminal on standard input
- **THEN** stderr carries `--validators-only needs a file or piped input` and the exit code is 2

### Requirement: Diagnostics go to stderr, values to stdout
Every line that reports a failure SHALL be written to stderr, prefixed
`poop:`, red when stderr is a terminal; program output and the
`No validation errors.` line SHALL go to stdout.

#### Scenario: An unreadable file
- **WHEN** `poop nope.py 2>err` runs
- **THEN** stdout is empty, `err` holds `poop: cannot read 'nope.py': No such file or directory` and the exit code is 1

#### Scenario: A validation error
- **WHEN** `poop prog.py 2>err` runs on a file containing `print(1)`
- **THEN** stdout is empty and `err` holds the `poop: print is forbidden` report with its source line and caret

### Requirement: Exit codes tell the failure kinds apart
`poop` SHALL exit 0 on success, 1 when the source cannot be read, 2 on a
parse error or a usage error, 3 when validation fails, 4 when the
program fails at run time and 130 when Ctrl-C stops it.

#### Scenario: Each kind
- **WHEN** `poop` runs on a missing file, a file with `x = (`, a file with `print(1)` and a file with `(1).at(0)`
- **THEN** the exit codes are 1, 2, 3 and 4 respectively

#### Scenario: Interrupted
- **WHEN** `poop -c 'Signal.raise_signal(Signal.SIGINT)'` runs
- **THEN** stderr ends with the traceback's `KeyboardInterrupt` and the exit code is 130

### Requirement: --format json reports validation errors as data
With `--validators-only --format json`, `poop` SHALL write to stdout one
JSON array of objects with `line`, `col`, `message` and `validator` keys,
sorted by position, and an empty array when the file is clean.

#### Scenario: Two errors
- **WHEN** `poop --validators-only --format json prog.py` runs on a file whose line 1 is `print(1)` and line 2 is `x = len([])`
- **THEN** stdout parses as `[{"line": 1, "col": 0, "message": "print is forbidden — use obj.print() instead", "validator": "no_print"}, {"line": 2, "col": 4, "message": "len() is forbidden — use obj.len() instead", "validator": "no_len"}]` and the exit code is 3

#### Scenario: A clean file
- **WHEN** the same command runs on `"x".print()`
- **THEN** stdout is `[]` and the exit code is 0

### Requirement: --version and -c
`poop --version` SHALL print `poop <version>` from the installed package
metadata and exit 0; `poop -c "<code>"` SHALL run `<code>` as a program
named `<string>`.

#### Scenario: Version
- **WHEN** `poop --version` runs
- **THEN** stdout matches `poop \d+\.\d+.*` and the exit code is 0

#### Scenario: Inline code
- **WHEN** `poop -c '"abc".len().print()'` runs
- **THEN** stdout is `3` and the exit code is 0

### Requirement: python -m poop is the module entry point
`python -m poop …` SHALL behave exactly as `poop …` does.

#### Scenario: Running an example through -m
- **WHEN** `python -m poop examples/basics/hello_world.py` runs
- **THEN** stdout is `Hello, World!` and the exit code is 0

### Requirement: The words after the program are its arguments
The command SHALL hand the words after the program's file, `-` or `-c`
code to the program, where `Argparse`'s `parse_args()` reads them, and SHALL
name the program after its file, `-` or `-c`. `poop`'s own options SHALL be
read wherever they stand, and the words after `--` SHALL all be the
program's.

#### Scenario: A file's arguments
- **WHEN** `poop prog.py ana --times 2` is run and `prog.py` prints the words `parse_known_args` leaves over
- **THEN** it prints `ana --times 2`

#### Scenario: After a double dash
- **WHEN** `poop prog.py -- --version -c` is run with the same program
- **THEN** it prints `--version -c`

#### Scenario: -c with words
- **WHEN** `poop -c code a b` is run
- **THEN** the code runs with `a b` as its arguments

#### Scenario: A usage error
- **WHEN** a program's parser needs `name` and `poop prog.py` is run
- **THEN** the command exits with code 2 and standard error ends with `error: the following arguments are required: name`

#### Scenario: Help
- **WHEN** `poop prog.py -- --help` is run with a parser described as `Greets.`
- **THEN** the command exits with code 0 and standard output holds `Greets.`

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
