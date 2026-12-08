# sqlite3-type Specification

## Purpose

`Sqlite3`, the injected class that mirrors Python's `sqlite3` module: its
constants and functions, the connection, cursor, row and blob it answers, the
blocks it calls back, and what it refuses.

## Requirements

### Requirement: Sqlite3 is reachable and has no instances
`Sqlite3` SHALL be in scope in every program with no import, SHALL answer
`Sqlite3` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Sqlite3.name().print()`
- **THEN** it prints `Sqlite3`

#### Scenario: Instantiating it
- **WHEN** a program runs `Sqlite3()`
- **THEN** a `TypeError` is raised reading `Sqlite3 has no instances — send its functions to the class, as in Sqlite3.connect(":memory:")`

### Requirement: Constants are attributes and functions are messages
`Sqlite3` SHALL answer every documented constant of Python 3.15's `sqlite3`
as an attribute, and every documented function as a message with its
parameters, except `PrepareProtocol`, `load_extension`,
`enable_load_extension` and `connect`'s `factory`.

#### Scenario: A constant
- **WHEN** a program runs `Sqlite3.SQLITE_OK.print()`
- **THEN** it prints `0`

#### Scenario: Completing a statement
- **WHEN** a program runs `Sqlite3.complete_statement("SELECT 1;").print()`
- **THEN** it prints `True`

### Requirement: A connection runs SQL and answers POOP values
`Sqlite3.connect` SHALL open a database in memory or on the disk, and the
`Connection` and `Cursor` it answers SHALL run statements with parameters and
answer rows as POOP values.

#### Scenario: Reading rows
- **WHEN** a program runs `c = Sqlite3.connect(":memory:")`, `c.execute("CREATE TABLE t (a)")`, `c.execute("INSERT INTO t VALUES (?)", (1,))` and `c.execute("SELECT a FROM t").fetchall().print()`
- **THEN** it prints `(1,)`

#### Scenario: A row by name
- **WHEN** a program sets `c.row_factory = Sqlite3.Row` and runs `c.execute("SELECT 1 AS a").fetchone().at("A").print()`
- **THEN** it prints `1`

#### Scenario: A file on the disk
- **WHEN** a program runs `Sqlite3.connect(Path("app.db")).close()`
- **THEN** `app.db` exists

### Requirement: Blocks stand for sqlite3's callables
A block SHALL be accepted wherever `sqlite3` takes a callable, SHALL be handed
POOP values, and SHALL have its answer handed back to SQLite.

#### Scenario: A SQL function
- **WHEN** a program runs `c.create_function("double", 1, lambda x: x * 2)` and `c.execute("SELECT double(2)").fetchone().at(0).print()`
- **THEN** it prints `4`

### Requirement: With commits or rolls back
`With` SHALL commit a connection when the body succeeds, roll it back when it
fails, and leave it open.

#### Scenario: A failed body
- **WHEN** a program inserts a row inside `With(lambda: c).do(…)` and the body raises
- **THEN** the row is not in the table

### Requirement: Errors are module mirrors
SQLite's failures SHALL be raised as the mirrors of `sqlite3`'s exceptions,
with SQLite's sentence, and a wrong kind of argument SHALL be refused in
POOP's words.

#### Scenario: A missing table
- **WHEN** a program runs `c.execute("SELECT * FROM nope")`
- **THEN** a `Sqlite3.OperationalError` is raised reading `no such table: nope`

#### Scenario: A wrong database
- **WHEN** a program runs `Sqlite3.connect(5)`
- **THEN** a `TypeError` is raised reading `#connect's database must be a str, a bytes or a path, got an int`
