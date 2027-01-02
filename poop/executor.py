import ast
import atexit
import builtins
import gc
import sys
import traceback
from contextlib import contextmanager
from itertools import islice
from types import CodeType, LazyImportType
from typing import TYPE_CHECKING, Literal, cast

from poop.errors import ExecutionError, Frame, Interrupted, Link, PoopError
from poop.types._bridge import to_python
from poop.types._message import too_deep
from poop.types._name_hint import name_hint
from poop.types._program_threads import wait_for_threads
from poop.types._unhandled import handle_unhandled
from poop.types.exceptions import (
    chain_links,
    describe,
    describe_chain,
    describe_uncaught,
    with_notes,
)
from poop.types.quitter import exit as _exit
from poop.types.quitter import quit as _quit

if TYPE_CHECKING:
    from collections.abc import Callable, Generator
    from types import FrameType

# The only Python builtins user code may reach. `exec` hands a program
# CPython's entire builtins namespace unless the globals dict already carries
# one, and POOP covers only the names it bans or rewrites — so without this
# `OSError`, `copyright` and `NotImplemented` would be naked natives one
# identifier away, answering `type object 'OSError' has no attribute 'print'`
# instead of POOP's `does not understand #print`, against
# `poop/types/exceptions.py`, which mirrors only the exceptions a program can
# reach. An allow-list closes the whole class of escapes at once, where a
# validator can only close the names someone thought to enumerate
# (`doc/adr/0040-programs-are-confined-to-a-builtins-allow-list.md`).
#
# Everything here is language machinery with no message-passing substitute —
# the argument ADR 18 makes for `super`
# (`doc/adr/0018-class-machinery-is-accepted-only-where-it-was-argued-for.md`).
# `__build_class__` is what the `class` statement calls; `__name__` is read
# while creating one. `__import__` is how CPython itself imports from a
# program's frame: the warning for a coroutine collected unawaited goes
# through it, and without it CPython prints `KeyError: '__import__'` in the
# warning's place. No program can reach it: `import` is refused by
# `no_import`, the bare name by `no_dunder_name`, a dunder read by ADR 33.
#
# `exit` and `quit` are the builtins Python's `site` adds, as POOP objects
# that raise `SystemExit`; builtins rather than injected names, so a program
# rebinds them as a Python program can
# (`doc/adr/0219-exit-and-quit-end-the-program-as-python-s-do.md`).
_ALLOWED_BUILTINS: dict[str, object] = {
    "__build_class__": builtins.__build_class__,
    "__import__": builtins.__import__,
    "__name__": "__poop__",
    "super": builtins.super,
    "classmethod": builtins.classmethod,
    "staticmethod": builtins.staticmethod,
    "property": builtins.property,
    "exit": _exit,
    "quit": _quit,
}


# One POOP message send is six Python frames, and only two of them are the
# program: the reader's method and the block it was written in. The other four
# are POOP getting out of its own way — `Block.__call__`, `_MethodBlock.__call__`
# twice (reading `self.count` and reading the branch message), and the branch
# method itself.
#
# ADR 34 says why that matters (`doc/adr/0034-only-the-exceptions-poop-can-reach-are-mirrored.md`):
# `RecursionError` is mirrored because recursion is POOP's substitute for
# every loop, which makes it the most reachable failure. Under CPython's
# default limit of 1000, a self-sending message runs 164 levels deep where the
# same recursion written as a Python function runs 998
# (`doc/adr/0061-the-recursion-limit-is-sized-by-frames-per-send.md`).
#
# Six thousand buys a POOP program roughly the thousand levels a Python program
# already gets, which is the honest target: a language should not be an order of
# magnitude shallower than the one it is built on, least of all the language
# that banned `for`. `while_true` and `while_false` are real Python `while`
# loops and have no ceiling at all, so this is about *structural* recursion —
# `examples/patterns/interpreter.py` walks a tree, and the depth follows the
# data.
#
# Safe to raise on 3.15, which is worth checking rather than assuming: CPython
# guards the C stack separately and answers a catchable `RecursionError`
# ("Stack overflow (used 8148 kB) while calling a Python object") rather than
# crashing. So the ceiling moves and the floor underneath it holds.
_FRAMES_PER_SEND = 6
_RECURSION_LIMIT = 1000 * _FRAMES_PER_SEND


@contextmanager
def _recursion_budget() -> Generator[None]:
    """The raised limit for the duration of one program, then the old one back.

    Raised, not set: a caller that has already asked for more keeps it. The
    REPL runs through `execute` per input, so each input runs under the
    budget and the prompt returns to the process's own. A library function
    that changed the interpreter's limit for good would be a side effect a
    test suite inherits without knowing: every test after the first POOP
    program, and pytest itself, would run at the raised limit.
    """
    previous = sys.getrecursionlimit()
    if previous >= _RECURSION_LIMIT:
        yield
        return
    sys.setrecursionlimit(_RECURSION_LIMIT)
    try:
        yield
    finally:
        sys.setrecursionlimit(previous)


def _user_lineno(exc: BaseException, filename: str) -> int | None:
    """Line of the deepest user-source frame, for the error message.

    Walk the traceback and keep the last frame whose filename matches the
    compiled program. Internal POOP frames (executor.py, the type methods)
    are skipped, so a failure inside `Int.__truediv__` still reports the
    user line that triggered it. Returns None when no user frame is present.

    ``traceback.walk_tb`` rather than ``traceback.extract_tb``: the second
    loads each frame's source through ``linecache`` and retains it in that
    module-global cache forever, and here only line numbers are needed.
    """
    user_lines = [
        lineno
        for frame, lineno in traceback.walk_tb(exc.__traceback__)
        if frame.f_code.co_filename == filename
    ]
    return user_lines[-1] if user_lines else None


# Where a program's namespace keeps the text of each source it ran, by
# filename: the program's, and in the REPL every input of the session. The name
# is reserved (`no_poop_prefix`), so no program can reach or replace it.
SOURCES = "_poop_sources"


def remember_source(namespace: dict[str, object], filename: str, source: str) -> None:
    """Keep `source` in `namespace`, for a traceback the program formats itself.

    In the namespace rather than in `linecache`, for ADR 93's reason: the text
    lives as long as the program that can quote it, and the REPL's namespace,
    which outlives each input, keeps every input a later frame may come from.
    """
    sources = namespace.setdefault(SOURCES, {})
    cast("dict[str, str]", sources)[filename] = source


def program_frames(
    exc: BaseException, namespace: dict[str, object]
) -> tuple[Frame, ...]:
    """The program's own frames in `exc`'s traceback, outermost first.

    A frame is the program's when its globals are the program's namespace:
    the module, its class bodies, its methods and its blocks all run there,
    and POOP's own modules and the standard library's each run in their own.
    In the REPL the namespace outlives the input, so a method defined at an
    earlier prompt is kept too. A block's frame is named `<block>`, the name
    it prints as, not CPython's `<lambda>`.

    The position is the instruction's (`co_positions`), so a renderer can
    underline the send that failed, as CPython's own traceback does.
    """
    frames: list[Frame] = []
    tb = exc.__traceback__
    while tb is not None:
        if tb.tb_frame.f_globals is namespace:
            frames.append(_frame_at(tb.tb_frame.f_code, tb.tb_lasti, tb.tb_lineno))
        tb = tb.tb_next
    return tuple(frames)


def program_stack(
    innermost: FrameType | None, namespace: dict[str, object]
) -> tuple[Frame, ...]:
    """The program's own frames that are waiting on `innermost`, outermost first."""
    frames: list[Frame] = []
    frame = innermost
    while frame is not None:
        if frame.f_globals is namespace:
            frames.append(_frame_at(frame.f_code, frame.f_lasti, frame.f_lineno))
        frame = frame.f_back
    return tuple(reversed(frames))


def _frame_at(code: CodeType, instruction: int, line: int | None) -> Frame:
    lineno, end_lineno, col, end_col = next(
        islice(code.co_positions(), instruction // 2, None), (None, None, None, None)
    )
    return Frame(
        code.co_filename,
        "<block>" if code.co_name == "<lambda>" else code.co_name,
        lineno if lineno is not None else line or 0,
        end_lineno,
        col,
        end_col,
    )


def _reported(exc: BaseException, namespace: dict[str, object]) -> str:
    """`exc` as an uncaught report words it, a misspelt name's hint included.

    The hint is the report's alone, as in CPython, whose traceback adds `Did
    you mean` to a text `str(e)` does not have
    (`doc/adr/0342-a-name-not-defined-is-hinted-in-the-report.md`).
    """
    hint = name_hint(exc, namespace)
    if hint is None:
        return describe_uncaught(exc)
    return with_notes(f"{describe(exc)} — {hint}", exc)


def _failure(
    message: str,
    exc: BaseException,
    filename: str,
    namespace: dict[str, object],
    kind: type[ExecutionError] = ExecutionError,
) -> ExecutionError:
    """The `ExecutionError`, or `kind`, reporting `exc` as `message`, with its traceback."""
    return kind(
        message,
        _user_lineno(exc, filename),
        tuple(describe_chain(exc)),
        frames=program_frames(exc, namespace),
        links=tuple(
            Link(caused, _reported(link, namespace), program_frames(link, namespace))
            for caused, link in chain_links(exc)
        ),
        filename=filename,
    )


def confine(namespace: dict[str, object]) -> None:
    """Bind the builtins allow-list in `namespace`, unless one is already there.

    `exec` and `eval` plant CPython's full `builtins` in any namespace that
    reaches them without a `__builtins__`, so whoever evaluates against a
    namespace before `execute` has seen it — the REPL's `:methods` and its
    completer — must confine it first, or the whole session answers
    `AttributeError` where a program answers `NameError`.
    """
    # setdefault, not assignment: the REPL reuses one namespace across inputs,
    # and a program is free to have been handed its own (tests do).
    namespace.setdefault("__builtins__", dict(_ALLOWED_BUILTINS))


def release_at_exit(namespace: dict[str, object]) -> None:
    """Have what the program bound in `namespace` go as Python's would at the exit.

    A program's namespace that holds a block or a class is in a cycle with it,
    so only a collection frees it, and one that finds it as garbage takes its
    objects as they were made: the file under a text file is closed before the
    text reaches it. A collection that still reaches the namespace puts them
    in the order it reaches them, the text file first. Python runs one before
    it lets go of `__main__`, and this does the same: a file left open is
    saved, and a `__del__` still finds the program's names.

    What fails as they go, or in a callback, is reported as the program's error
    is, with no frame of POOP's.

    Called before the program runs: `atexit` runs its hooks last registered
    first, so the program's own handlers run before this.
    """
    held = [namespace]
    # Runs second. The interpreter's own collection, after it, frees the names.
    atexit.register(held.clear)
    # Sent by `atexit`, not by a function here: a warning for what it finds, as
    # of a coroutine never awaited, would name this file as the line at fault.
    atexit.register(gc.collect)
    # Last, so what it loads at the exit is loaded before the first of these: a
    # load may start a collection, which would find the names as garbage.
    handle_unhandled()


def _compile(
    tree: ast.Module, filename: str, mode: Literal["exec", "single"]
) -> CodeType:
    """`tree` compiled in `mode`, with a compile-time failure as a PoopError.

    `"single"` is the REPL's mode — an expression statement echoes its value —
    and takes an `ast.Interactive` rather than the parsed module.
    """
    source: ast.Module | ast.Interactive = tree
    if mode == "single":
        source = ast.copy_location(ast.Interactive(body=tree.body), tree)
    try:
        return compile(source, filename=filename, mode=mode)
    except SyntaxError as exc:
        # ast.parse accepts some constructs that compile rejects (e.g. a
        # module-level `return`); surface them as a PoopError instead of
        # leaking a raw SyntaxError past the CLI's error handler.
        raise ExecutionError(exc.msg, exc.lineno) from exc


def _names_in(code: CodeType) -> Generator[str]:
    yield from code.co_names
    for const in code.co_consts:
        if isinstance(const, CodeType):
            yield from _names_in(const)


def _load_named_modules(code: CodeType, namespace: dict[str, object]) -> None:
    """Import the mirrored modules `code` names, before its first line runs.

    `namespace` holds each injected name as a lazy import. CPython resolves one
    when it is read, so this decides when, not whether: a module loads where a
    Python program's `import` lines run, not inside the block that first sends
    to it, which may be an exit handler, a thread, or the code `Timeit` times
    (`doc/adr/0325-a-mirrored-module-is-loaded-by-the-program-that-names-it.md`).

    `co_names` holds attribute names too, so a message spelt as an injected
    name loads that module early; nothing else comes of it.
    """
    for name in _names_in(code):
        value = namespace.get(name)
        if isinstance(value, LazyImportType):
            namespace[name] = value.resolve()


def execute(
    tree: ast.Module,
    filename: str = "<unknown>",
    namespace: dict[str, object] | None = None,
    *,
    mode: Literal["exec", "single"] = "exec",
    on_failure: Callable[[PoopError], None] | None = None,
) -> None:
    """Run the program, and raise what it failed with as a `PoopError`.

    `on_failure` is told of the failure before the wait for the program's
    threads, so a report is not held back by one that never ends.
    """
    code = _compile(tree, filename, mode)
    ns: dict[str, object] = namespace if namespace is not None else {}
    confine(ns)
    with _recursion_budget():
        try:
            with _worded(filename, ns):
                _load_named_modules(code, ns)
                exec(code, ns)  # noqa: S102
        except PoopError as failure:
            if on_failure is not None:
                on_failure(failure)
            raise
        finally:
            # A program ends when its last thread that is not a daemon ends,
            # as Python's interpreter waits for them before it exits, whether
            # the main thread returned, failed or called `exit()`: inside the
            # budget, so those threads recurse as deep as the program. The
            # REPL's prompt returns at once, as Python's does.
            if mode == "exec":
                with _worded(filename, ns):
                    wait_for_threads()


@contextmanager
def _worded(filename: str, ns: dict[str, object]) -> Generator[None]:
    """Turn what the block raises into the `PoopError` that reports it."""
    try:
        yield
    except SystemExit as exc:
        # The program's exit, left to end the process with its status as
        # Python's does. A code built by `SystemExit.raise_(3)` is a POOP
        # `Int`, which Python's exit would print instead of reading as the
        # status, so it leaves as its native.
        raise SystemExit(to_python(exc.code)) from None
    except RecursionError as exc:
        # Reworded here rather than in `describe`, which every failure passes
        # through: this one is about the *interpreter's* budget, not about
        # anything the program's own objects said.
        message = with_notes(f"RecursionError: {too_deep()}", exc)
        raise _failure(message, exc, filename, ns) from exc
    except KeyboardInterrupt as exc:
        # Ctrl-C, reported as Python reports it, with the traceback, and
        # ending the program with an interrupt's status
        # (`doc/adr/0236-keyboardinterrupt-is-mirrored-and-reported.md`).
        raise _failure(describe_uncaught(exc), exc, filename, ns, Interrupted) from exc
    # The root, not `Exception`: a program's own `class Stop(BaseException)`, a
    # `BaseExceptionGroup` and a `CancelledError` sit beside it, and are
    # reported as any failure is.
    except BaseException as exc:
        raise _failure(_reported(exc, ns), exc, filename, ns) from exc
