# file-descriptors Specification

## Purpose

What answers an operating-system file descriptor, an `int`, and what takes one:
files, pipes, processes, signals and the directory a relative path starts at.

## Requirements

### Requirement: What holds a descriptor answers it
A `File`, a response of `Urllib.request` and a `Multiprocessing` connection
SHALL answer `fileno`, and a `Multiprocessing` process its `sentinel`, as an
`int`. One that has none SHALL raise what Python raises.

#### Scenario: A file on the disk
- **WHEN** `a.txt` holds `hello` and a program runs `Os.fstat(Path("a.txt").open().fileno()).st_size.print()`
- **THEN** it prints `5`

#### Scenario: A stream in memory
- **WHEN** a program runs `Io.StringIO().fileno()`
- **THEN** an `Io.UnsupportedOperation` is raised reading `fileno`

#### Scenario: A process that has not started
- **WHEN** a program runs `Multiprocessing.Process().sentinel`
- **THEN** a `ValueError` is raised reading `process not started`

### Requirement: What takes a descriptor takes one from any object
`Select` SHALL watch, and `Subprocess` SHALL redirect to, a descriptor or any
object that answers `fileno`.

#### Scenario: Waiting on a connection
- **WHEN** `a, b = Multiprocessing.Pipe()`, `b.send("x")` and a program runs `(Select.select([a], [], [], 0).at(0) == [a]).print()`
- **THEN** it prints `True`

### Requirement: A connection fills a buffer
`recv_bytes_into(buf, offset=0)` SHALL write the bytes received to `buf` from
`offset` on and answer how many there are. A `buf` too short SHALL raise
`Multiprocessing.BufferTooShort` holding them.

#### Scenario: From an offset
- **WHEN** the other end sent `b"abc"` and a program runs `buf = bytearray(5)` and `a.recv_bytes_into(buf, 2).print()`
- **THEN** it prints `3`, and `buf` holds two zero bytes and `abc`

#### Scenario: Memory that cannot be written
- **WHEN** a program runs `a.recv_bytes_into(b"abc")`
- **THEN** a `TypeError` is raised reading `#recv_bytes_into writes to a bytearray or to a memoryview of one, got a bytes`

### Requirement: A signal is written to a descriptor and sent through one
`Signal.set_wakeup_fd` SHALL answer the descriptor it replaced, and Python
SHALL write each signal's number to the one it was given.
`Signal.pidfd_send_signal` SHALL send a signal to the process a descriptor
stands for.

#### Scenario: A signal wakes a pipe
- **WHEN** `w` is the non-blocking end of `r, w = Os.pipe()`, `SIGUSR1` has a handler, and a program runs `Signal.set_wakeup_fd(w)`, `Signal.pidfd_send_signal(Os.pidfd_open(Os.getpid()), Signal.SIGUSR1)` and `(list(Os.read(r, 9)) == [Signal.SIGUSR1]).print()`
- **THEN** it prints `True`

### Requirement: A relative path starts at a directory's descriptor
`Shutil.rmtree` and `chown`, and `Os.mkdir`, `remove`, `rename` and `open`,
SHALL take Python's `dir_fd` keywords.

#### Scenario: Making a directory under another
- **WHEN** `top = Os.open("top", Os.O_RDONLY)` and a program runs `Os.mkdir("made", dir_fd=top)`
- **THEN** `top/made` is a directory

#### Scenario: A str for a descriptor
- **WHEN** a program runs `Os.remove("a", dir_fd="b")`
- **THEN** a `TypeError` is raised reading `#remove's dir_fd must be an int, got a str`

### Requirement: A failed call names its descriptor
A call that fails on a descriptor SHALL raise the `OSError` mirror with the
number in its sentence.

#### Scenario: A descriptor that is not open
- **WHEN** a program runs `Os.stat(99999)`
- **THEN** an `OSError` is raised reading `Bad file descriptor: 99999`
