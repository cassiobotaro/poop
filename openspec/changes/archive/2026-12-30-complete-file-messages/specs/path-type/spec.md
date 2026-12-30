## ADDED Requirements

### Requirement: A file answers what Python's file of its kind answers
A `File` SHALL answer `buffer`, `errors`, `newlines`, `line_buffering`,
`write_through` and `reconfigure` when it is text, `raw`, `peek`, `read1` and
`readinto1` when it is bytes, `readall` and `closefd` when it has no buffer,
and `detach`. One its kind lacks in Python SHALL be refused as a message not
understood.

#### Scenario: Looking ahead
- **WHEN** `a.txt` holds `hello` and a program runs `f = Path("a.txt").open("rb")`, `f.peek(1).slice(0, 1).print()` and `f.read().print()`
- **THEN** it prints `b'h'` and then `b'hello'`

#### Scenario: Bytes on standard output
- **WHEN** a program runs `Sys.stdout.buffer.write(b"raw\n")`
- **THEN** standard output receives `raw`

#### Scenario: Another kind's message
- **WHEN** a program sends `peek` to a file opened as text
- **THEN** an `AttributeError` is raised reading `File does not understand #peek — Python's file of this kind does not answer it`
