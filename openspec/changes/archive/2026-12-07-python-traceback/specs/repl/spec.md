# Spec Delta

## ADDED Requirements

### Requirement: The REPL traceback quotes every input it names
A run-time failure at the prompt SHALL be reported as the CLI reports one,
and a frame from an earlier input SHALL be quoted from that input, named
`<repl-N>` after the prompt that read it.

#### Scenario: A method defined at an earlier prompt
- **WHEN** the session defines `class A(Object)` whose `go` answers `1 / 0` at its first input, then runs `A().go()` at its second
- **THEN** stderr holds `  File "<repl-2>", line 1, in <module>`, `    A().go()`, then `  File "<repl-1>", line 3, in go`, `    return 1 / 0`, and ends in `ZeroDivisionError: division by zero`
