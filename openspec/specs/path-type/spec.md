# path-type Specification

## Purpose

`Path`, the injected class that is Python's `pathlib.Path`: how it builds
paths, the properties it answers as messages, how it reaches the disk, the
`File` it opens, and the rest of `pathlib` on its class side.

## Requirements

### Requirement: Path is reachable and builds paths
`Path` SHALL be in scope in every program with no import, SHALL answer `Path`
to `name()`, and SHALL build a path from `str`s and paths, joined with `/` or
`joinpath`, as `pathlib.Path` does.

#### Scenario: Its name
- **WHEN** a program runs `Path.name().print()`
- **THEN** it prints `Path`

#### Scenario: Joining
- **WHEN** a program runs `(Path("data") / "in.txt").print()`
- **THEN** it prints `data/in.txt`

#### Scenario: A wrong segment
- **WHEN** a program runs `Path(5)`
- **THEN** a `TypeError` is raised reading `#Path expects a str or a path, got an int`

#### Scenario: Shadowing it
- **WHEN** a program contains `Path = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Python's properties are attributes
A path SHALL hold `name`, `suffix`, `suffixes`, `stem`, `parent`, `parents`,
`parts`, `anchor`, `drive` and `root` as read-only attributes, with the values
Python's properties hold, as POOP values.

#### Scenario: The suffix
- **WHEN** a program runs `Path("a/b.tar.gz").suffix.print()`
- **THEN** it prints `.gz`

#### Scenario: The parent
- **WHEN** a program runs `Path("a/b.txt").parent.print()`
- **THEN** it prints `a`

### Requirement: A path reaches the disk as Python's does
A path SHALL answer every public method of Python 3.15's `pathlib.Path` but
`with_segments` and `parser`, under its name and with its parameters, and
SHALL reach the disk with no restriction.

#### Scenario: Writing and reading a file
- **WHEN** a program runs `Path("n.txt").write_text("hi").print()` and then `Path("n.txt").read_text().print()`
- **THEN** it prints `2` and then `hi`

#### Scenario: Listing a directory
- **WHEN** a directory `d` holds `a.txt` and a program runs `Path("d").iterdir().map(lambda p: p.name).sorted().print()`
- **THEN** it prints `a.txt`

#### Scenario: Outside the current directory
- **WHEN** a program runs `Path.home().exists().print()`
- **THEN** it prints `True`

### Requirement: A file opened by a path is a File
`p.open(...)` SHALL answer a `File` that reads and writes `str` in text mode
and `bytes` in binary mode, walks its lines with every collection message,
and is closed by `With`.

#### Scenario: Walking lines under With
- **WHEN** `l.txt` holds `a\nb\n` and a program runs `With(lambda: Path("l.txt").open()).do(lambda f: f.do(lambda line: line.strip().print()))`
- **THEN** it prints `a` and then `b`, and the file is closed

#### Scenario: A text file refuses bytes
- **WHEN** a program writes `b"x"` to a file opened with `"w"`
- **THEN** a `TypeError` is raised reading `#write expects a str, got a bytes`

### Requirement: A failure on the disk is raised as its mirror
An `OSError` SHALL be raised as the mirror of its class, worded as CPython's
sentence without the `[Errno N]` prefix.

#### Scenario: A missing file
- **WHEN** a program runs `Path("nope.txt").read_text()`
- **THEN** the program fails with `FileNotFoundError: No such file or directory: 'nope.txt'`

#### Scenario: Caught by name
- **WHEN** a program runs `Try(lambda: Path("nope").read_text()).except_(FileNotFoundError, lambda e: e.kind().name().print()).run()`
- **THEN** it prints `FileNotFoundError`

### Requirement: The rest of pathlib is on Path's class side
`Path.PurePath`, `Path.PurePosixPath` and `Path.PureWindowsPath` SHALL be
paths that never touch the disk, and `Path.UnsupportedOperation` SHALL be a
mirror under `NotImplementedError`.

#### Scenario: A Windows path on any system
- **WHEN** a program runs `Path.PureWindowsPath("C:/a/b").drive.print()`
- **THEN** it prints `C:`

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
