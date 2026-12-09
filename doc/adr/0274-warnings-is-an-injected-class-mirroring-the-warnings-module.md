# 274. Warnings is an injected class mirroring the warnings module

Date: 2026-12-08

## Status

Accepted

Amends [34. Only the exceptions POOP can reach are mirrored](0034-only-the-exceptions-poop-can-reach-are-mirrored.md)

Amends [272. Getpass is an injected class mirroring the getpass module](0272-getpass-is-an-injected-class-mirroring-the-getpass-module.md)

Amended by [291. A decorator a mirror holds answers a block a program sends the target](0291-a-decorator-a-mirror-holds-answers-a-block-a-program-sends-the-target.md)

## Context

A POOP program that wants to tell its reader that something is off, without stopping, prints a line of its own. `import warnings` is refused (ADR 9), and with it the channel Python programs and the stdlib share: a warning names the line that raised it, is shown once per place by default, and a filter can silence it or turn it into an error.

The modules POOP mirrors already warn. `getpass` warns when there is no terminal, `locale.getdefaultlocale` is deprecated, a coroutine collected unawaited raises a `RuntimeWarning`. ADR 272 left `GetPassWarning` under `Exception` because POOP had no `Warning` tree, and the batch's proposal left `warnings` to a decision of its own.

ADR 34 mirrors the exceptions a program can reach and no others. The `Warning` classes were out because nothing raised them where a program could see. A program that warns picks its category itself, so every class of the tree becomes reachable at once.

`warnings.__all__` holds `warn`, `warn_explicit`, `showwarning`, `formatwarning`, `filterwarnings`, `simplefilter`, `resetwarnings`, `catch_warnings` and `deprecated`. The project owner approved `warn`, the filters and `catch_warnings` entered with `With`, mirroring the `Warning` tree.

Python's `warn` walks the stack to name the line: `stacklevel=1` names the caller of `warn`. Under POOP the caller is POOP's own `Warnings.warn`, and between two lines of a program sit POOP's frames for each message sent. The module a filter matches is read from the frame's globals, where a POOP program has no `__name__`.

## Decision

`Warnings` is injected into every program beside the other injected classes. It has no instances. It is built as `Contextlib` is (ADR 221).

- `Warning` and its eleven builtin subclasses, `UserWarning`, `DeprecationWarning`, `PendingDeprecationWarning`, `SyntaxWarning`, `RuntimeWarning`, `FutureWarning`, `ImportWarning`, `UnicodeWarning`, `BytesWarning`, `ResourceWarning` and `EncodingWarning`, are mirrored beside the builtin exceptions, `Warning` under `Exception`, as in Python. They are names a program writes, as `ValueError` is. This amends ADR 34: the `Warning` tree is mirrored whole, since a program reaches every class of it by naming it.
- `warn(message, category=None, stacklevel=1, source=None)` takes a `str` or a `Warning` instance and a `Warning` class, `UserWarning` when absent. The line it names is the program's: `stacklevel` counts the program's own frames, skipping POOP's, and a count past the program's module names `<sys>`, as Python does past a script's. The program is `__main__` to a filter, so a program's own `DeprecationWarning` is shown by default, as a script's is.
- `filterwarnings(action, message="", category=Warning, module="", lineno=0, append=False)`, `simplefilter(action, category=Warning, lineno=0, append=False)` and `resetwarnings()` change CPython's own filters. A filter on a mirror matches the native class too, so `simplefilter("error", DeprecationWarning)` also turns a mirrored module's warning into an error.
- `catch_warnings(*, record=False, action=None, category=Warning, lineno=0, append=False)` is a manager `With` enters. The body is handed `None`, or with `record=True` a `list` that each warning raised inside is appended to, as a `WarningMessage` with `message`, `category`, `filename`, `lineno` and `line`, instead of being shown. The filters are put back when the body ends.
- A warning turned into an error by a filter is raised as its mirror, caught as `except_(UserWarning, …)` and reported as `UserWarning: …`.
- `GetPassWarning` is mirrored under `UserWarning`, as in Python. This amends ADR 272. `getpass` still does not emit it.

`showwarning` and `formatwarning`, hooks a Python program replaces by assigning to the module, `warn_explicit`, which takes a module's registry and globals by hand, `deprecated`, a decorator, `warn`'s `skip_file_prefixes` and `catch_warnings`'s `module` are left out.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Warnings.warn("x", ValueError)` answers `#warn's category must be a Warning class, got the class ValueError`. An unknown action keeps Python's sentence, `invalid action: 'loud'`.

## Consequences

- `import warnings` is answered with `import is forbidden — warnings is already in scope as Warnings, as in Warnings.warn("careful")`. The general sentence lists `Warnings` among the injected names.
- A program's own class named `Warnings`, or bound to one of the twelve `Warning` names, is refused as a shadow, as `ValueError` is.
- The filters are the process's. A program run alone starts from Python's defaults; in the REPL, a filter set by one input holds for the next, as in Python's.
- `tests/test_types/test_warnings.py` holds `Warnings` to `warnings.__all__`, less the names left out.
