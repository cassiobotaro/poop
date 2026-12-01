# Spec Delta

## ADDED Requirements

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
