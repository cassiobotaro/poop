## ADDED Requirements

### Requirement: What is under a wrapper is the object it was given
`buffer` and `detach` of an `Io.TextIOWrapper` SHALL answer the object the
program built it from, and a detached wrapper SHALL refuse to be read.

#### Scenario: The bytes written as text
- **WHEN** a program runs `t = Io.TextIOWrapper(Io.BytesIO(), encoding="utf-8")`, `t.write("olá")` and `t.detach().getvalue().print()`
- **THEN** it prints `b'ol\xc3\xa1'`

#### Scenario: Reading a detached one
- **WHEN** a program runs `t.detach()` and then `t.read()`
- **THEN** a `ValueError` is raised reading `underlying buffer has been detached`
