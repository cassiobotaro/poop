## ADDED Requirements

### Requirement: A caught error answers args and add_note
A caught error SHALL answer `args` with what the exception was built from, as a
`Tuple` of POOP values, an exception CPython raised among them as a caught
error. CPython's own sentence SHALL be answered in the words `message()` has
for it. `args` SHALL be assignable, and `add_note(text)` SHALL attach a line
to the exception, still there when `raise_()` signals it again.

#### Scenario: args
- **WHEN** a handler for `ValueError.raise_("x", 5)` runs `e.args.repr().print()`
- **THEN** it prints `('x', 5)`

#### Scenario: A sentence of CPython's
- **WHEN** a handler for the `TypeError` of `"a" + 1` runs `e.args.repr().print()`
- **THEN** it prints `('str does not understand #+ with an int',)`

#### Scenario: A note and a re-raise
- **WHEN** a handler for `ValueError.raise_("x")` runs `e.add_note("while reading")` and then `e.raise_()`, and nothing catches it
- **THEN** the report ends with `ValueError: x` and then `while reading`

## MODIFIED Requirements

### Requirement: A caught error forwards the exception's own state
A caught error SHALL answer a public attribute that the exception's class
stored on the instance, and `has_attr`, `get_attr` and `dir` SHALL see it;
names that are methods of the exception or dunders SHALL stay refused.

#### Scenario: A field stored by __init__ is read in the handler
- **WHEN** `class Field(Exception)` stores `self.code = code` in `__init__` and a handler for `Field.raise_(code=7)` prints `e.code`
- **THEN** it prints `7`

#### Scenario: has_attr and dir see the field
- **WHEN** the same handler prints `e.has_attr("code")` and `e.dir().includes("code")`
- **THEN** both print `True`

#### Scenario: A native method is still refused
- **WHEN** the same handler reads `e.with_traceback`
- **THEN** an `AttributeError` is raised reading `Field does not understand #with_traceback — #with_traceback is Python's; POOP does not offer it`
