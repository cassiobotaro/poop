# 273. Traceback is an injected class formatting a caught error

Date: 2026-12-08

## Status

Accepted

## Context

A handler that catches an error can read its kind, its message, its cause and its context (`Error`), but not where it happened. The uncaught report shows that, as CPython's traceback (ADR 93), and stops the program. A program that logs a failure and goes on has only `Logging`'s `exception` (ADR 181), which writes to a logger. `import traceback` is refused (ADR 9).

`traceback.__all__` holds three kinds of names. Some format an exception: `format_exception`, `format_exc`, `print_exc`, `print_exception`, `format_exception_only`, `print_last`. Some hand out the frames themselves or a stack: `extract_tb`, `extract_stack`, `walk_tb`, `walk_stack`, `format_tb`, `format_stack`, `print_tb`, `print_stack`, `format_list`, `print_list`, `clear_frames`, `FrameSummary`, `StackSummary` and `TracebackException`. A frame carries its globals and locals, and with them the interpreter's own modules, which POOP keeps out of a program's reach; a POOP program has no frame or traceback object to pass to the second kind. The third kind is ADR 93's renderer, which already lays out a failure as CPython's: the program's frames only, a block named `<block>`, the failing send underlined, a recursion collapsed and the chain in CPython's order.

Two scopes were weighed: the whole module, with frames mirrored as POOP objects, or the three messages that turn a caught error into text. The request was the second.

## Decision

`Traceback` is injected into every program beside the other injected classes. It has no instances. It is built as `Getpass` is (ADR 272).

- `format_exception(exc, /, *, limit=None, chain=True)` takes a caught error, or an exception the program built, and answers a `list` of `str`s, one line to an item, each ending in a newline. `limit` and `chain` are keyword-only: CPython's positional `value` and `tb` belong to the legacy form, which takes a traceback object.
- `format_exc(limit=None, chain=True)` answers the error being handled as one `str`.
- `print_exc(limit=None, file=None, chain=True)` writes it to standard error, or to the `File` opened as text it is given, an `Io.StringIO` included, and answers `None`.
- The text is ADR 93's report of the same failure, in plain text, from the program's own frames down to the frame that caught it, as CPython's traceback is. `limit` cuts each exception of the chain as CPython does: a positive one keeps the outermost frames, a negative one the innermost, and with no frame left the error's sentence stands alone. `chain=False` leaves the chain out.
- Outside a handler, `format_exc` answers `NoneType: None` and a newline, and `print_exc` prints it, as CPython's do; `None.class_name()` answers `NoneType` in POOP too.
- A frame's source line is quoted from the source the program ran, kept in its namespace under a reserved name, so the REPL quotes an earlier input as the uncaught report does, and `linecache` is not used.

Every other name of `traceback.__all__` is left out.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Traceback.format_exception(5)` answers `#format_exception's exc must be an error, got an int`.

## Consequences

- `import traceback` is answered with `import is forbidden — traceback is already in scope as Traceback, as in Traceback.format_exc()`. The general sentence lists `Traceback`.
- A program's own class named `Traceback` is refused as a shadow of an injected name.
- A program can log, keep or show where a failure happened and go on running.
- No frame, locals or globals reach a program: a debugger, a stack inspector or a test runner that walks frames cannot be written in POOP.
- `print_exc` is not coloured, as CPython's is not unless asked, and `Traceback` loads `rich`, which the report uses, only when a program formats a traceback.
- `tests/test_types/test_traceback.py` holds `Traceback` to the three names.
