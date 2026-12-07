# repl Specification

## Purpose

The process-wide state the REPL changes for the length of a session and
puts back when it ends.

## Requirements

### Requirement: The REPL leaves sys.ps1 and sys.ps2 as it found them
When a session ends, `sys.ps1` and `sys.ps2` SHALL hold what they held before
it, and SHALL be absent when they were absent before, so a library that asks
`hasattr(sys, "ps1")` to detect an interactive interpreter is answered as it
was before the session.

#### Scenario: A process that had no prompts
- **WHEN** a REPL session is run in a process where `hasattr(sys, "ps1")` is `False` and `hasattr(sys, "ps2")` is `False`
- **THEN** after the session both answer `False` again, and `sys.displayhook` is the one from before

#### Scenario: A process that had prompts
- **WHEN** a REPL session is run in a process where `sys.ps1` is `"P> "`
- **THEN** after the session `sys.ps1` is `"P> "`

### Requirement: Every REPL diagnostic goes to stderr
A sentence the REPL writes about a failure or a misuse — an unknown
meta-command, a missing argument, an unknown `:explain` topic — SHALL go to
stderr prefixed `poop:`; only values, listings and help go to stdout.

#### Scenario: An unknown explain topic
- **WHEN** `:explain banana` is entered and stderr is discarded
- **THEN** stdout holds only the `Known constructs:` listing, and stderr (when kept) holds `poop: no :explain topic for 'banana'.`

#### Scenario: A missing argument
- **WHEN** `:methods` is entered with no argument
- **THEN** stderr holds `poop: usage: :methods <expr>` and stdout holds nothing for that input

### Requirement: The history file is the session's, not the process's
The REPL SHALL read and write the history file it was given, defaulting to
`~/.poop_history`, and SHALL touch no history and no readline state when
standard input is not a terminal.

#### Scenario: A test session leaves the user's history alone
- **WHEN** a `Repl` is built with a temporary history path and run to completion
- **THEN** `~/.poop_history` has the same content and modification time as before

### Requirement: :help names the affordances the REPL has
`:help` SHALL list `_` as the last answered value, Tab completion of
messages, and the persisted history alongside the meta-commands.

#### Scenario: help lists the three
- **WHEN** `:help` is entered
- **THEN** the output contains `_` with `last result`, `Tab` with `complete`, and `history`

### Requirement: The refusal of exit and quit names the way out of the REPL
In the REPL, the refusal of `exit` and `quit` SHALL say how the session is
left. A program run from a file or with `-c` SHALL keep the sentence without
the hint.

#### Scenario: exit() at the prompt
- **WHEN** `exit()` is entered at the prompt
- **THEN** the REPL reports `exit() is forbidden — POOP offers no substitute; Ctrl+D leaves the REPL` and the session goes on

#### Scenario: quit() at the prompt
- **WHEN** `quit()` is entered at the prompt
- **THEN** the REPL reports `quit() is forbidden — POOP offers no substitute; Ctrl+D leaves the REPL`

#### Scenario: A program keeps the plain sentence
- **WHEN** `poop -c 'exit()'` is run
- **THEN** standard error holds `exit() is forbidden — POOP offers no substitute` and no mention of the REPL

### Requirement: A syntax error at the prompt points where a file's does
A syntax error in an input entered at the prompt SHALL be reported with the
sentence, the line and the caret the same text gets when it is run from a
file, unless the prompt's own report points further into the input, by line
and then by column, in which case the prompt's report SHALL be shown. An
input a file's parser accepts and the prompt refuses SHALL keep the prompt's
own report.

#### Scenario: A mistake at the end of the input
- **WHEN** `x = 1 +` is entered at the prompt
- **THEN** stderr holds `poop: invalid syntax`, the line `  1 | x = 1 +` and a caret under the column after the `+`, as `poop -c 'x = 1 +'` shows it

#### Scenario: A hinted mistake at the end of the input
- **WHEN** `x.print().` is entered at the prompt
- **THEN** stderr holds `poop: invalid syntax — a statement ends with its line; drop the period`, the line `  1 | x.print().` and a caret under the column after the period

#### Scenario: A missing colon
- **WHEN** `if x` is entered at the prompt
- **THEN** stderr holds `poop: expected ':'`, the line `  1 | if x` and a caret under the column after the `x`

#### Scenario: A mistake before a comment
- **WHEN** `x = 1 + # c` is entered at the prompt
- **THEN** stderr holds `poop: invalid syntax`, the line `  1 | x = 1 + # c` and a caret under the `#`

#### Scenario: A mistake on a later line of the input
- **WHEN** `class A:` and then `    x = 1 +` are entered at the prompt
- **THEN** stderr holds `poop: invalid syntax`, the second line under the number `2` and a caret under the column after the `+`

#### Scenario: A mistake in the middle of the line
- **WHEN** `x print` is entered at the prompt
- **THEN** stderr holds `poop: invalid syntax — if print is a message, write obj.print()`, the line `  1 | x print` and a caret under the `p`, as it did before

#### Scenario: An input a file's parser accepts
- **WHEN** `return` is entered at the prompt
- **THEN** stderr holds `poop: 'return' outside function` and the line `  1 | return`, with no caret

#### Scenario: A mistake inside a bracket that is still open
- **WHEN** `c.if_true_if_false(` and then `    lambda: x print,` are entered at the prompt
- **THEN** stderr holds `poop: invalid syntax. Perhaps you forgot a comma? — or, if print is a message, write obj.print()`, the line `  2 |     lambda: x print,` and a caret under the `x`

#### Scenario: An unhinted mistake inside a bracket that is still open
- **WHEN** `xs = [` and then `    1 2,` are entered at the prompt
- **THEN** stderr holds `poop: invalid syntax. Perhaps you forgot a comma?`, the line `  2 |     1 2,` and a caret under the `1`

#### Scenario: A bracket left open with nothing after the mistake
- **WHEN** `c.if_true(` and then `    lambda: x print` are entered at the prompt
- **THEN** stderr holds `poop: '(' was never closed`, the line `  1 | c.if_true(` and a caret under the `(`

#### Scenario: A statement after a class body with no blank line
- **WHEN** `class A:`, then `    pass` and then `x.at(0) = 3` with no indentation are entered at the prompt
- **THEN** stderr holds `poop: cannot assign to the answer of a message — to change an element, write obj.at_put(key, value)`, the line `  3 | x.at(0) = 3` and a caret under the `x`

### Requirement: The REPL traceback quotes every input it names
A run-time failure at the prompt SHALL be reported as the CLI reports one,
and a frame from an earlier input SHALL be quoted from that input, named
`<repl-N>` after the prompt that read it.

#### Scenario: A method defined at an earlier prompt
- **WHEN** the session defines `class A(Object)` whose `go` answers `1 / 0` at its first input, then runs `A().go()` at its second
- **THEN** stderr holds `  File "<repl-2>", line 1, in <module>`, `    A().go()`, then `  File "<repl-1>", line 3, in go`, `    return 1 / 0`, and ends in `ZeroDivisionError: division by zero`
