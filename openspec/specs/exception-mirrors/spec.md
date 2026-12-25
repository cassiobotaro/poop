# exception-mirrors Specification

## Purpose
An exception instance built by a program — `ValueError("x")`, or an instance
of a class derived from one — answers the same messages a caught error does
and refuses the `BaseException` natives the class side already refuses.

## Requirements

### Requirement: A built exception answers message, kind and raise_
An exception instance SHALL answer `message()` with its text as a `Str`,
`kind()` with its class, and `raise_()` by signalling itself, so it can be
handed around and raised later like a caught `Error`.

#### Scenario: message and kind
- **WHEN** a program runs `e = ValueError("x")`
- **THEN** `e.message()` prints `x` and `e.kind().name()` prints `ValueError`

#### Scenario: A built exception is raised later
- **WHEN** a program runs `Try(lambda: ValueError("x").raise_()).except_(ValueError, lambda e: e.message().print()).run()`
- **THEN** it prints `x`

#### Scenario: A user subclass with fields
- **WHEN** a program defines `class Field(Exception)` whose `__init__(self, code)` stores `self.code` and runs `Field(7).raise_()` inside a `Try`
- **THEN** the handler's `e.kind().name()` prints `Field`

### Requirement: A built exception prints as a caught one does
`print()` on an exception instance SHALL produce `<Kind>: <message>`, the bare
kind when the message is empty, and `repr()` SHALL answer the same text,
never CPython's `ValueError('x')`.

#### Scenario: print
- **WHEN** a program runs `ValueError("x").print()`
- **THEN** it prints `ValueError: x`

#### Scenario: An empty message
- **WHEN** a program runs `ValueError().print()`
- **THEN** it prints `ValueError`

### Requirement: A built exception is raised from a cause
An exception instance SHALL answer `raise_from(cause)` by signalling itself
with `cause` as its cause, as `raise X from Y` does. `cause` SHALL be a
caught error or a built exception instance; `None` SHALL signal it with no
cause and its context suppressed, as `raise X from None` does.

#### Scenario: From a caught error
- **WHEN** a handler for `ZeroDivisionError` runs `KeyError("outer").raise_from(e)` and an outer handler for `KeyError` prints `e.cause().kind().name()`
- **THEN** it prints `ZeroDivisionError`

#### Scenario: From a built exception
- **WHEN** a handler for `KeyError` catches `KeyError("outer").raise_from(ValueError("inner"))` and prints `e.cause().message()`
- **THEN** it prints `inner`

#### Scenario: From None
- **WHEN** a handler for `ZeroDivisionError` runs `KeyError("outer").raise_from(None)` and an outer handler for `KeyError` prints `e.cause().is_none()` and `e.context().is_none()`
- **THEN** both print `True`

### Requirement: raise_from refuses anything but one exception or None
`raise_from` SHALL refuse a missing cause, more than one cause, a value that
is not an exception and an exception class, naming what it takes.

#### Scenario: A value
- **WHEN** a program runs `KeyError("outer").raise_from(5)`
- **THEN** a `TypeError` is raised reading `#raise_from takes an exception or none, got an int`

#### Scenario: A class
- **WHEN** a program runs `KeyError("outer").raise_from(ValueError)`
- **THEN** a `TypeError` is raised reading `#raise_from takes an exception or none, got the class ValueError`

#### Scenario: Nothing
- **WHEN** a program runs `KeyError("outer").raise_from()`
- **THEN** a `TypeError` is raised reading `#raise_from takes an exception or none, got nothing`

#### Scenario: Two causes
- **WHEN** a program runs `KeyError("outer").raise_from(ValueError("a"), ValueError("b"))`
- **THEN** a `TypeError` is raised reading `#raise_from takes an exception or none, got 2 arguments`

### Requirement: raise_ on a built exception takes no argument
`raise_()` on an exception instance SHALL refuse any argument with CPython's
wrong-arity sentence, naming the exception's class as CPython would. The
sentence has no hint to give, so POOP does not reword it.

#### Scenario: One argument
- **WHEN** a program runs `ValueError("x").raise_(1)`
- **THEN** a `TypeError` is raised reading `ValueError.raise_() takes 1 positional argument but 2 were given`

### Requirement: TimeoutError is mirrored under OSError
`TimeoutError` and `OSError` SHALL be names a program can write, and
`TimeoutError` SHALL sit under `OSError` as in CPython's tree, so a handler
for either catches a timeout.

#### Scenario: Caught by its parent
- **WHEN** an awaited `Try` over a body that outlasts `Async.timeout(0.01)` has `except_(OSError, lambda e: e.kind().name())`
- **THEN** it answers `TimeoutError`

#### Scenario: Raised and reported
- **WHEN** a program runs `TimeoutError.raise_("slow")` at module level
- **THEN** the program fails with `TimeoutError: slow`

#### Scenario: OSError's parent
- **WHEN** a program prints `TimeoutError.is_subclass(Exception)`
- **THEN** it prints `True`

### Requirement: BaseException is the root every mirror sits under
`BaseException` SHALL be a name a program can write, the root of every mirror
as in CPython's tree, so `except_(BaseException, …)` catches what
`except_(Exception, …)` lets through. `UnboundLocalError` SHALL be mirrored
under `NameError`, and `IOError` and `EnvironmentError` SHALL name the
`OSError` mirror.

#### Scenario: An exit is caught
- **WHEN** a program runs `Try(lambda: exit(3)).except_(BaseException, lambda e: e.class_name().print()).run()`
- **THEN** it prints `SystemExit`

#### Scenario: A local read before its assignment
- **WHEN** a method reads a local before assigning it, under `except_(NameError, lambda e: e.class_name().print())`
- **THEN** it prints `UnboundLocalError`

#### Scenario: IOError is OSError
- **WHEN** a program prints `IOError == OSError`
- **THEN** it prints `True`

### Requirement: CancelledError is mirrored outside Exception
`CancelledError` SHALL be a name a program can write, outside `Exception` as
in CPython's tree, and SHALL name the cause of an expired timeout.

#### Scenario: The cause of a timeout
- **WHEN** a program awaits a body that outlasts `Async.timeout(0.01)` with no handler
- **THEN** the uncaught report reads `TimeoutError` and then `caused by CancelledError`

#### Scenario: Read from a handler
- **WHEN** an awaited `Try` catches that `TimeoutError` with `lambda e: e.cause().kind().name()`
- **THEN** it answers `CancelledError`

#### Scenario: Not an Exception
- **WHEN** a program prints `CancelledError.is_subclass(Exception)`
- **THEN** it prints `False`

### Requirement: SystemExit is mirrored outside Exception
`SystemExit` SHALL be a name a program can write, outside `Exception` as in
CPython's tree. `exit(code)` and `quit(code)` SHALL raise it with the code, a
handler SHALL read the code as `e.code`, and an uncaught one SHALL end the
program with the code as its status, as Python's does.

#### Scenario: Caught
- **WHEN** a program runs `Try(lambda: exit(3)).except_(SystemExit, lambda e: e.code.print()).run()`
- **THEN** it prints `3`

#### Scenario: Not an Exception
- **WHEN** a program prints `SystemExit.is_subclass(Exception)`
- **THEN** it prints `False`

#### Scenario: Uncaught
- **WHEN** `poop -c 'exit(3)'` is run
- **THEN** the process exits with status 3

### Requirement: KeyboardInterrupt is mirrored outside Exception
`KeyboardInterrupt` SHALL be a name a program can write, outside `Exception`
as in CPython's tree, so a program catches Ctrl-C to tidy up. Uncaught, it
SHALL be reported with its traceback, as any uncaught failure is, and the
program SHALL exit 130.

#### Scenario: Caught
- **WHEN** a program runs `Try(lambda: Signal.raise_signal(Signal.SIGINT)).except_(KeyboardInterrupt, lambda e: "tidied".print()).run()`
- **THEN** it prints `tidied` and goes on

#### Scenario: Not an Exception
- **WHEN** a program prints `KeyboardInterrupt.is_subclass(Exception)`
- **THEN** it prints `False`

#### Scenario: Uncaught
- **WHEN** `poop -c 'KeyboardInterrupt.raise_()'` is run
- **THEN** standard error ends with `KeyboardInterrupt` and the process exits with status 130

### Requirement: The OSError classes a file operation raises are mirrored
`FileNotFoundError`, `FileExistsError`, `PermissionError`, `IsADirectoryError`
and `NotADirectoryError` SHALL be names a program can write, each under
`OSError` as in CPython's tree.

#### Scenario: Under OSError
- **WHEN** a program runs `PermissionError.superclass().name().print()`
- **THEN** it prints `OSError`

#### Scenario: Caught by the parent
- **WHEN** a program runs `Try(lambda: Path("nope").unlink()).except_(OSError, lambda e: e.message().print()).run()`
- **THEN** it prints `No such file or directory: 'nope'`

### Requirement: Import, memory and buffer errors are mirrored
`ImportError`, `ModuleNotFoundError`, `ImportCycleError`, `MemoryError` and
`BufferError` SHALL be names a program can write, each where CPython's tree
puts it, so a handler is given the class that was raised and not `Exception`.

#### Scenario: A pickle naming a missing module
- **WHEN** a program runs `Try(lambda: Pickle.loads(b"cnosuchmodule\nthing\n.")).except_(ImportError, lambda e: e.kind().name().print()).run()`
- **THEN** it prints `ModuleNotFoundError`

### Requirement: ReferenceError is mirrored
`ReferenceError` SHALL be a name a program can write, under `Exception`, so a
handler is given the class a dead `Weakref.proxy` raises.

#### Scenario: A proxy whose object is gone
- **WHEN** a program runs `Try(lambda: ReferenceError.superclass().name().print()).run()`
- **THEN** it prints `Exception`

### Requirement: Exception groups are mirrored
`BaseExceptionGroup` SHALL be a root under `BaseException` and
`ExceptionGroup` a class under it, each built from a message and a list of
exceptions. `BaseExceptionGroup` SHALL answer an `ExceptionGroup` when every
member is an `Exception`. A group SHALL answer `exceptions`, `split`,
`subgroup` and `derive`, each member as a caught `Error`, and an uncaught
group SHALL be reported with each member on an indented line under it.

#### Scenario: A group's parts
- **WHEN** a program runs `ExceptionGroup("boom", [ValueError("a"), TypeError("b")]).split(ValueError).print()`
- **THEN** it prints `ExceptionGroup: boom (1 sub-exception) ExceptionGroup: boom (1 sub-exception)`

#### Scenario: A group of exceptions only
- **WHEN** a program runs `BaseExceptionGroup("m", [ValueError("x")]).kind().print()`
- **THEN** it prints `ExceptionGroup`

#### Scenario: A non-exception member
- **WHEN** a program runs `ExceptionGroup("m", [5])`
- **THEN** it fails with `TypeError: #ExceptionGroup holds exceptions, got an int`

### Requirement: The rest of the OSError family is mirrored
`BlockingIOError`, `ChildProcessError`, `ConnectionError`, `BrokenPipeError`,
`ConnectionAbortedError`, `ConnectionRefusedError`, `ConnectionResetError`,
`InterruptedError` and `ProcessLookupError` SHALL be names a program can
write, each where CPython's tree puts it. A caught or built `OSError` SHALL
answer `errno`, `strerror`, `filename` and `filename2`, and `OSError(errno,
strerror)` SHALL build the subclass the number names.

#### Scenario: A missing process
- **WHEN** a program runs `Try(lambda: Os.kill(999999999, 0)).except_(ProcessLookupError, lambda e: (e.errno == Errno.ESRCH).print()).run()`
- **THEN** it prints `True`

#### Scenario: Built from its fields
- **WHEN** a program runs `OSError(2, "gone", "f.txt").print()`
- **THEN** it prints `FileNotFoundError: [Errno 2] gone: 'f.txt'`

### Requirement: The Warning tree is mirrored under Exception
`Warning` and its eleven builtin subclasses SHALL be names a program can
write, `Warning` under `Exception` and the rest under `Warning`, as in
CPython's tree.

#### Scenario: Caught by its parent
- **WHEN** a filter set to `error` turns `Warnings.warn("boom", RuntimeWarning)` into an error inside a `Try` with `except_(Warning, lambda e: e.kind().name())`
- **THEN** it answers `RuntimeWarning`

### Requirement: The Unicode family is mirrored under ValueError
`UnicodeError`, `UnicodeEncodeError`, `UnicodeDecodeError` and
`UnicodeTranslateError` SHALL be mirrored in Python's tree, and a caught one
SHALL answer `encoding`, `object`, `start`, `end` and `reason`. A program
SHALL build one from POOP values, as a Python program builds one.

#### Scenario: Catching an encoding failure as a ValueError
- **WHEN** a program runs `Try(lambda: "é".encode("ascii")).except_(ValueError, lambda e: e.kind().name().print()).run()`
- **THEN** it prints `UnicodeEncodeError`

#### Scenario: Building one
- **WHEN** a program runs `UnicodeEncodeError("ascii", "é", 0, 1, "bad").print()`
- **THEN** it prints `UnicodeEncodeError: 'ascii' codec can't encode character '\xe9' in position 0: bad`

#### Scenario: Building one from the wrong kind
- **WHEN** a program runs `UnicodeEncodeError(1, "é", 0, 1, "bad")`
- **THEN** a `TypeError` is raised reading `#UnicodeEncodeError's encoding must be a str, got an int`

### Requirement: The program's own error passes a wrapper as raised
An error the program's code raised inside a call POOP wraps — in a block the
call takes, a method Python's protocol reaches or a signal handler that fires
while the call waits — SHALL reach the program with its class, its message and
its cause. A wrapper SHALL word only the errors Python's or POOP's own code
raised under the call.

#### Scenario: Raised by a signal handler while sleeping
- **WHEN** a program defines `class Bad(ValueError)`, installs a `SIGALRM` handler that runs `Bad("late").raise_from(KeyError("why"))`, sets a timer and calls `Time.sleep(3)` inside a `Try` that prints `e.kind().name()` and `e.cause().message()`
- **THEN** it prints `Bad why`

#### Scenario: A nested refusal keeps POOP's words
- **WHEN** a program reads an option holding `localhost:5432` with `getint`
- **THEN** a `ValueError` is raised reading `#getint cannot read 'localhost:5432' as an int`

### Requirement: A built exception answers args and add_note
An exception instance SHALL answer `args`, an attribute, with a `Tuple` of the
POOP values it was built from, and SHALL let it be assigned any collection.
`add_note(text)` SHALL attach a line to the exception and answer `None`.

#### Scenario: args
- **WHEN** a program runs `ValueError("x", 5).args.repr().print()`
- **THEN** it prints `('x', 5)`

#### Scenario: Assigned
- **WHEN** a program assigns `e.args = [1, 2]` to `e = ValueError("x")` and prints `e.args.repr()`
- **THEN** it prints `(1, 2)`

#### Scenario: Assigned a value that is no collection
- **WHEN** a program runs `ValueError("x").set_attr("args", 5)`
- **THEN** a `TypeError` is raised reading `#args expects a collection, got an int`

#### Scenario: A note that is no str
- **WHEN** a program runs `ValueError("x").add_note(5)`
- **THEN** a `TypeError` is raised reading `#add_note's note must be a str, got an int`

### Requirement: An uncaught error is reported with its notes
The uncaught report SHALL print each note of an error, and of each error in
its chain, on lines of its own under that error's sentence. `message()`,
`print()` and `repr()` SHALL leave notes out.

#### Scenario: Reported
- **WHEN** a program sends `add_note("while reading")` to `e = ValueError("x")` and runs `e.raise_()`
- **THEN** the report ends with `ValueError: x` and then `while reading`

#### Scenario: Printed
- **WHEN** the same program runs `e.print()` instead
- **THEN** it prints `ValueError: x`

### Requirement: with_traceback is refused on the instance
`with_traceback` SHALL be refused on an exception instance with the sentence
the class side answers. The class side SHALL refuse `args` and `add_note` too,
naming the caught error as what answers them.

#### Scenario: with_traceback
- **WHEN** a program reads `ValueError("x").with_traceback`
- **THEN** an `AttributeError` is raised reading `ValueError does not understand #with_traceback — #with_traceback is Python's; POOP does not offer it`

#### Scenario: args asked of the class
- **WHEN** a program reads `ValueError.args`
- **THEN** an `AttributeError` is raised reading `ValueError does not understand #args — #args is Python's; a caught error answers #args`
