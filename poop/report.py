"""How a POOP error looks on a terminal: a traceback, or the message, the line and a caret.

The exception classes in `poop/errors.py` declare what is read here. The two
front ends, `cli.py` and `repl.py`, import this module, and `Traceback` imports
it only when a program formats a traceback, so raising or catching an error
never loads `rich`.
"""

import re
import unicodedata
from itertools import starmap
from traceback import FrameSummary, StackSummary
from typing import TYPE_CHECKING

from rich.syntax import Syntax
from rich.text import Text

from poop.console import error_line, in_colour
from poop.errors import ExecutionError

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from rich.console import Console

    from poop.errors import Frame, PoopError


# Python's tokenizer ends a line only on \n, \r\n or \r, so those are the breaks
# the reported lineno counts. str.splitlines() also breaks on \v, \f, \x1c-\x1e,
# \x85, U+2028 and U+2029 — all legal inside a source file — which would number
# the lines differently from the parser and point at the wrong one.
_LINE_BREAK = re.compile(r"\r\n|\r|\n")

# One reusable highlighter for the single offending source line. `ansi_dark`
# maps onto the terminal's own 16-colour palette rather than a fixed truecolor
# theme, so the caret line adapts to the user's scheme; the console decides
# whether any of it is emitted, so a pipe still gets plain text.
_PY_SYNTAX = Syntax("", "python", theme="ansi_dark")


def _error_location(exc: PoopError, source: str | None) -> tuple[int, str] | None:
    """The line number and its source text, or None when neither is available.

    Returns None when the exception carries no line, when there is no source to
    quote, or when the line falls outside it — the cases where a caller can only
    show the bare message.
    """
    lineno = exc.lineno
    lines = _LINE_BREAK.split(source) if source is not None else []
    if lineno is None or not 1 <= lineno <= len(lines):
        return None
    return lineno, lines[lineno - 1]


def _quoted(line: str) -> str:
    """The source line as it is printed, with tabs already expanded.

    A tab is one character and eight columns, so quoting it raw would put the
    caret in the indentation of every tab-indented file — and the terminal
    would expand those tabs from the start of the *printed* line, which begins
    with the gutter, so its stops would not land where the file's do.
    Expanding here leaves no tab for the terminal to interpret; `_caret_column`
    measures the same expansion, so the two cannot disagree.
    """
    return line.expandtabs()


def _column_width(char: str) -> int:
    """The columns one character takes: a combining mark none, a wide one two."""
    if unicodedata.combining(char):
        return 0
    if unicodedata.east_asian_width(char) in {"W", "F"}:
        return 2
    return 1


def _display_width(text: str) -> int:
    """How many terminal columns `text` occupies.

    The third conversion in the same family as the two below, and the same
    argument: a tab is one character wide to `len` and eight to the reader, and
    a CJK ideograph is one character wide to `len` and **two**. `len` measures
    the first correctly only because `_quoted` has already expanded it.

    Wide and full-width characters count two, combining marks count zero — the
    two cases Unicode gives a stable answer for. A decomposed `á` is `a` plus
    U+0301: legal Python source, visually identical to the precomposed form,
    and two characters to `len`, so a caret measured by `len` would run *past*
    its target there, as it would fall short on CJK and emoji.

    Grapheme clusters are where this stops, deliberately. A ZWJ emoji family is
    seven code points and one column, flag sequences are two and two, and
    terminals disagree about several of them; `unicodedata` has no answer and a
    `wcwidth` dependency is not a trade worth making for a caret.
    """
    return sum(map(_column_width, text))


def _caret_column(line: str, col: int) -> int:
    # Three conversions, in this order. ast reports col_offset as a UTF-8 *byte*
    # offset while the gutter prints characters, so a non-ASCII character
    # earlier on the line would push the caret one column right per extra byte;
    # then the prefix is expanded like the quoted line, since a tab is one
    # character wide to `len` and eight to the reader; then it is measured in
    # the columns a terminal actually spends on it, since the caret line is
    # spaces — one column each — and the quoted line is not.
    prefix = line.encode("utf-8")[:col].decode("utf-8", errors="replace")
    return _display_width(_quoted(prefix))


def _line_gutter(lineno: int) -> str:
    """The `  N | ` prefix that precedes the quoted source line."""
    return f"  {lineno} | "


def _caret_gutter(lineno: int) -> str:
    """The blank-numbered gutter aligning the caret under the source line."""
    return "  " + " " * len(str(lineno)) + " | "


# The style `render_error` reads as "syntax-highlight this segment" rather
# than as a rich style name.
_CODE = "code"


def _error_segments(exc: PoopError, source: str | None) -> list[tuple[str, str]]:
    """The error's layout once, as `(text, style)` pairs.

    `poop:` and the message, the numbered gutter quoting the offending line,
    and a caret under the column. `format_error` keeps the texts and
    `render_error` the styles, so the two cannot disagree on the layout.

    The position is stated once. With the source line in view, the gutter
    carries the line number and the caret the column, so the `(line N, col M)`
    suffix that `__str__` appends is dropped as repetition; with no line to
    point at, that suffix is the only clue and stays.
    """
    # The chain goes last, under the line it explains: the source line and
    # caret belong to the final exception, the only one with a location.
    links = [(f"\n  {link}", "red") for link in exc.chain]
    location = _error_location(exc, source)
    if location is None:
        return [(f"poop: {exc}", "red"), *links]
    lineno, line = location
    segments = [
        (f"poop: {exc.message}\n", "red"),
        (_line_gutter(lineno), "dim"),
        (_quoted(line), _CODE),
    ]
    if exc.col_offset is not None:
        segments += [
            (f"\n{_caret_gutter(lineno)}", "dim"),
            (" " * _caret_column(line, exc.col_offset) + "^", "red"),
        ]
    return segments + links


# CPython's own sentences, so a POOP traceback reads as Python's does.
_HEADER = "Traceback (most recent call last):\n"
_CAUSED = "\nThe above exception was the direct cause of the following exception:\n\n"
_HANDLING = "\nDuring handling of the above exception, another exception occurred:\n\n"

# How many times a run of frames is shown before the rest of it is counted:
# CPython's `traceback._RECURSIVE_CUTOFF`. Recursion is POOP's substitute for
# every loop, and one level of it is a method and its block, so a run here is
# up to four frames long where CPython collapses only one.
_SHOWN_REPEATS = 3
_LONGEST_RUN = 4

# The style of a line `format_frame_summary` underlines the failing send with.
_UNDERLINE = frozenset("~^")


def _frame_lines(frame: Frame, sources: Mapping[str, str]) -> str:
    """One frame as CPython's traceback prints it, underline included.

    The source comes from `sources`, never from `linecache`, which would read
    the file again and keep it for the life of the process; a frame whose
    source is not at hand is printed with its `File` line alone.
    """
    source = sources.get(frame.filename)
    lines = _LINE_BREAK.split(source) if source is not None else []
    end = frame.end_lineno if frame.end_lineno is not None else frame.lineno
    quoted = (
        "\n".join(lines[frame.lineno - 1 : end]) if frame.lineno <= len(lines) else ""
    )
    summary = FrameSummary(
        frame.filename,
        frame.lineno,
        frame.name,
        lookup_line=False,
        line=quoted,
        end_lineno=frame.end_lineno,
        colno=frame.col_offset,
        end_colno=frame.end_col_offset,
    )
    return StackSummary().format_frame_summary(summary)


def _key(frame: Frame) -> tuple[str, str, int]:
    return frame.filename, frame.name, frame.lineno


def _collapsed(frames: Sequence[Frame]) -> list[Frame | tuple[int, int]]:
    """`frames`, with a run repeated past `_SHOWN_REPEATS` counted, not shown.

    A run is up to `_LONGEST_RUN` frames repeated back to back, the shortest
    found first; `(length, repeats)` stands for the repeats left out.
    """
    keys = [_key(frame) for frame in frames]
    out: list[Frame | tuple[int, int]] = []
    i = 0
    while i < len(frames):
        for length in range(1, _LONGEST_RUN + 1):
            run = keys[i : i + length]
            repeats = 1
            while keys[i + repeats * length : i + (repeats + 1) * length] == run:
                repeats += 1
            if repeats > _SHOWN_REPEATS:
                out.extend(frames[i : i + _SHOWN_REPEATS * length])
                out.append((length, repeats - _SHOWN_REPEATS))
                i += repeats * length
                break
        else:
            out.append(frames[i])
            i += 1
    return out


def _repeated(length: int, repeats: int) -> str:
    # CPython's sentence for one frame; a longer run is counted in frames.
    lines = "line" if length == 1 else f"{length} frames"
    times = "time" if repeats == 1 else "times"
    return f"  [Previous {lines} repeated {repeats} more {times}]\n"


def _frame_segments(text: str) -> list[tuple[str, str]]:
    """A formatted frame, split into the `File` line, the code and its underline."""
    segments = []
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if line.startswith("  File "):
            segments.append((line, "dim"))
        elif stripped and set(stripped) <= _UNDERLINE:
            segments.append((line, "red"))
        else:
            segments.append((line.rstrip("\n"), _CODE))
            segments.append(("\n", ""))
    return segments


def _stack_segments(
    frames: Sequence[Frame], sources: Mapping[str, str]
) -> list[tuple[str, str]]:
    segments: list[tuple[str, str]] = []
    for item in _collapsed(frames):
        if isinstance(item, tuple):
            segments.append((_repeated(*item), "dim"))
        else:
            segments += _frame_segments(_frame_lines(item, sources))
    return segments


def format_stack(frames: Sequence[Frame], sources: Mapping[str, str]) -> str:
    """The frames of a program still running, as a traceback lists them."""
    return "".join(text for text, _ in _stack_segments(frames, sources))


def _failure_segments(
    frames: Sequence[Frame], message: str, sources: Mapping[str, str]
) -> list[tuple[str, str]]:
    """One exception as CPython prints it: header, frames, then its sentence."""
    if not frames:
        return [(message, "red")]
    return [(_HEADER, ""), *_stack_segments(frames, sources), (message, "red")]


def _traceback_segments(
    exc: ExecutionError, sources: Mapping[str, str]
) -> list[tuple[str, str]]:
    """The whole report of a run-time failure, in CPython's order.

    The chain comes first, the exception furthest back at the top, each
    followed by CPython's sentence for how it leads to the next, and the
    failure that stopped the program last, where the reader's eye lands.
    """
    segments: list[tuple[str, str]] = []
    for link in reversed(exc.links):
        segments += _failure_segments(link.frames, link.message, sources)
        segments.append(("\n" + (_CAUSED if link.caused else _HANDLING), ""))
    return segments + _failure_segments(exc.frames, exc.message, sources)


def format_traceback(failure: ExecutionError, sources: Mapping[str, str]) -> str:
    """`failure` as CPython's traceback, in plain text, whatever its frames.

    `Traceback` formats a caught error with it, as the uncaught report would
    print it. An error with no frame of the program, as one built and never
    raised, is its sentence alone, as CPython prints one with no traceback.
    """
    return "".join(text for text, _ in _traceback_segments(failure, sources))


def _sources(
    exc: ExecutionError, source: str | None, sources: Mapping[str, str] | None
) -> dict[str, str]:
    """Every source a frame of `exc` can be quoted from, the program's included."""
    known = dict(sources or {})
    if exc.filename is not None and source is not None:
        known[exc.filename] = source
    return known


def _segments(
    exc: PoopError, source: str | None, sources: Mapping[str, str] | None
) -> list[tuple[str, str]]:
    if isinstance(exc, ExecutionError) and exc.frames:
        return _traceback_segments(exc, _sources(exc, source, sources))
    return _error_segments(exc, source)


def format_error(
    exc: PoopError, source: str | None, sources: Mapping[str, str] | None = None
) -> str:
    """Render an error, with the offending source line and a caret under it.

    Shared by the CLI and the REPL so one program reports the same way on both
    surfaces. The REPL needs the quote as much as the CLI: a bare message would
    cite a line and column in a buffer already scrolled away. This is the
    plain-text form; `render_error` is the coloured, syntax-highlighted form a
    terminal gets.

    A run-time failure is a traceback laid out as CPython's: `source` quotes
    the program's own frames, and `sources` the frames of other inputs, such
    as a method defined at an earlier REPL prompt.
    """
    return "".join(text for text, _ in _segments(exc, source, sources))


def _styled(text: str, style: str) -> Text:
    if style != _CODE:
        return Text(text, style=style)
    highlighted = _PY_SYNTAX.highlight(text)
    highlighted.rstrip()  # the highlighter appends a trailing newline
    return highlighted


def render_error(
    exc: PoopError, source: str | None, sources: Mapping[str, str] | None = None
) -> Text:
    """Coloured, syntax-highlighted form of `format_error` for a terminal.

    Same segments — the message is red, the gutter dim, and the quoted line is
    Python-highlighted. Callers use it only when the destination console has
    colour; elsewhere `format_error`'s plain string is printed instead, so
    pipes and `NO_COLOR` are unaffected.
    """
    return Text.assemble(*starmap(_styled, _segments(exc, source, sources)))


def report(
    exc: PoopError,
    source: str | None,
    console: Console,
    sources: Mapping[str, str] | None = None,
) -> None:
    """Print `exc` on `console` the way both front ends do.

    A colour terminal gets the syntax-highlighted `render_error`; a pipe or
    `NO_COLOR` gets `format_error`'s plain text, with rich's markup and
    highlighting off so a `[` in the source is printed rather than parsed.
    """
    traced = isinstance(exc, ExecutionError) and bool(exc.frames)
    if not traced and _error_location(exc, source) is None:
        error_line(console, format_error(exc, source))
    elif in_colour(console):
        console.print(render_error(exc, source, sources), soft_wrap=True)
    else:
        console.print(
            format_error(exc, source, sources),
            soft_wrap=True,
            highlight=False,
            markup=False,
        )
