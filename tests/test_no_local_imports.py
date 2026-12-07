"""No function-local import fires anywhere a program can take the interpreter.

A cycle in `poop/types` is broken by a module-level `lazy from` import (PEP
810), resolved on first use and a plain global after that; a function-local
import is never written, and ruff's `PLC0415` says so statically. This is the
dynamic half: it records every import whose caller is a function under `poop/`
while the hot operations run, and again while every example program runs, and
expects none — a regression names the file and line that reintroduced one, and
catches the import ruff cannot see, fired through `exec`, a transformer or a
path it does not walk. Timing is deliberately not asserted: CI timing is noise,
and each change's measurement is recorded in its design document.
"""

import builtins
import contextlib
import dis
import io
import sys
from typing import TYPE_CHECKING

import pytest

from poop import Interpreter
from poop.transformers.int import IntTransformer
from poop.types._argument import an_int
from poop.types.boolean import true
from poop.types.complex import Complex
from poop.types.float import Float
from poop.types.int import Int
from poop.types.list import List
from poop.types.string import Str
from tests._support import EXAMPLE_FILES, example_id

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Mapping, Sequence
    from pathlib import Path
    from types import CodeType, ModuleType


def _is_import_statement(code: CodeType, offset: int) -> bool:
    """Whether the instruction at `offset` is an `import` the function wrote.

    C code imports through `__import__` too, and has no frame of its own, so
    the import is reported against the Python function that called it:
    `date.strftime` imports `time` from inside the wrapper that sends it. Only
    an `IMPORT_NAME` is an import POOP spelled.
    """
    return any(
        ins.offset == offset and ins.opname == "IMPORT_NAME"
        for ins in dis.get_instructions(code)
    )


@contextlib.contextmanager
def _recording_imports() -> Generator[list[tuple[str, int, str]]]:
    """Every `poop/`-internal import fired from inside a function, by site."""
    fired: list[tuple[str, int, str]] = []
    real_import = builtins.__import__

    def counting(
        name: str,
        globals: Mapping[str, object] | None = None,  # noqa: A002 — `__import__`'s own names
        locals: Mapping[str, object] | None = None,  # noqa: A002
        fromlist: Sequence[str] | None = (),
        level: int = 0,
    ) -> ModuleType:
        frame = sys._getframe(1)
        code = frame.f_code
        if (
            "poop/" in code.co_filename
            and code.co_name != "<module>"
            and _is_import_statement(code, frame.f_lasti)
        ):
            fired.append(
                (code.co_filename.split("poop/")[-1], frame.f_lineno, code.co_name)
            )
        return real_import(name, globals, locals, fromlist, level)

    # ty refuses to assign over a stub-declared function even with the same
    # signature; the swap is the point of the test.
    builtins.__import__ = counting  # ty: ignore[invalid-assignment]
    try:
        yield fired
    finally:
        builtins.__import__ = real_import


def _hot_operations() -> dict[str, Callable[[], object]]:
    a, b, f, c = Int(3), Int(4), Float(2.5), Complex(1j)
    xs = List(Int(1), Int(2), Int(3))
    s = Str("ab")
    int_alias = IntTransformer.BINDINGS["_poop_int_cls"]
    return {
        "Int < Int": lambda: a < b,
        "Int == Int": lambda: a == b,
        "Int + Int": lambda: a + b,
        "Int * Float": lambda: a * f,
        "Int ** Int": lambda: a**b,
        "Int == Complex": lambda: a == c,
        "an_int(Int)": lambda: an_int(a, "x", "r"),
        "(5).abs()": lambda: a.abs(),
        "xs.at(0)": lambda: xs.at(Int(0)),
        "xs.map(block)": lambda: xs.map(lambda x: x),
        "xs.filter(block)": lambda: xs.filter(lambda x: x),
        '"ab".len()': lambda: s.len(),
        "true.if_true(block)": lambda: true.if_true(lambda: 1),
        "obj.print()": lambda: a.print(),
        "int == int": lambda: int_alias == int_alias,
        "obj.repr()": lambda: xs.repr(),
        # The two paths `Object`'s former hooks sat on.
        "Int(3)": lambda: Int(3),
        '"ab"._value': lambda: s._value,
    }


def test_the_hot_paths_fire_no_local_import() -> None:
    operations = _hot_operations()
    with contextlib.redirect_stdout(io.StringIO()):
        for run in operations.values():
            run()  # warm-up: the lazy imports resolve here, once
        with _recording_imports() as fired:
            for run in operations.values():
                for _ in range(3):
                    run()
    assert fired == [], "\n".join(
        f"{f}:{line}  {fn}" for f, line, fn in sorted(set(fired))
    )


def test_the_recorder_sees_a_local_import() -> None:
    """A recorder that stopped seeing imports would report a clean run."""

    def cold() -> None:
        from poop.types.tuple import Tuple  # noqa: PLC0415

        assert Tuple

    # Spelled as a function in this file, which `pytest` runs from the repo
    # root, so its filename carries `poop/` the way the wrappers' do.
    with _recording_imports() as fired:
        cold()
    assert fired and fired[0][2] == "cold"


def test_every_hot_operation_still_runs() -> None:
    """The operations are real sends, not stubs: each one answers without raising."""
    with contextlib.redirect_stdout(io.StringIO()):
        for run in _hot_operations().values():
            run()


# Every program under `examples/` that does not wait on `input`.
_EXAMPLES = [path for path in EXAMPLE_FILES if "input(" not in path.read_text()]


@pytest.fixture(scope="module")
def warm_interpreter() -> None:
    """Every lazy edge resolved, once, before any example is recorded.

    A `lazy from` import fires on first use and is a plain global after
    that, so the first program to touch a module would be blamed for an
    import that is the language's own. The warm-up ran inside the one test
    that held every program; as a module fixture it runs once for all the
    cases below, and the recorded pass is one case per program, so a
    failure names the program that reintroduced the import.
    """
    with contextlib.redirect_stdout(io.StringIO()):
        for path in _EXAMPLES:
            Interpreter().run_source(path.read_text())


def test_the_corpus_is_not_empty() -> None:
    """Guard against the parametrize below silently skipping every example."""
    assert len(_EXAMPLES) > 30


@pytest.mark.parametrize("example", _EXAMPLES, ids=example_id)
@pytest.mark.usefixtures("warm_interpreter")
def test_no_example_fires_a_local_import(example: Path) -> None:
    with (
        contextlib.redirect_stdout(io.StringIO()),
        _recording_imports() as fired,
    ):
        Interpreter().run_source(example.read_text())
    assert fired == [], "\n".join(
        f"{f}:{line}  {fn}" for f, line, fn in sorted(set(fired))
    )
