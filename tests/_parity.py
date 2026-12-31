"""Run one program twice, in Python and in POOP, and see what each one shows.

`tests/test_python_parity.py` holds the pairs and what they must agree on; this
module only runs them. Each side is a process of its own, in a directory of its
own, so a program is free to fork, to end itself or to leave files behind.

What is compared is the *values* a program prints, not its lines: Python's
`print(a, b)` is `a.print()` and `b.print()` in POOP, and `List.print` joins
its elements with spaces. So each side's `print` is replaced by a probe that
writes one line of JSON per value, its `str` and its `repr`.
"""

import ast
import json
import os
import re
import subprocess
import sys
from contextlib import suppress
from dataclasses import dataclass
from typing import IO, TYPE_CHECKING, Self, cast

from tests._support import REPO_ROOT

if TYPE_CHECKING:
    from pathlib import Path

# A program still running after this many seconds is stopped by SIGALRM.
_TIMEOUT = 30

# Python's side of the probe. `print(e)` is `e.message().print()` in POOP, so an
# exception shows its message; a class answers its bare name to `repr` (ADR 14).
_PYTHON_PROBE = """
def print(*values, sep=" ", end="\\n", file=None, flush=False):
    import builtins, json
    for value in values:
        if isinstance(value, BaseException):
            value = str(value)
        text = value.__name__ if isinstance(value, type) else repr(value)
        builtins.print(json.dumps([str(value), text]), file=file, flush=True)
"""

_POOP_PROBE = """
class ParityProbe(Object):
    def show(self, value, file=None):
        Json.dumps([str(value), value.repr()]).print(file=file, flush=True)
"""

# On its own, as in `at 0x7f3a`: a random token may hold `0x7` among its letters.
_ADDRESS = re.compile(r"(?<![\w-])0x[0-9a-f]+(?![\w-])")


@dataclass(frozen=True)
class Outcome:
    """What a program left: the values it showed, its status and its files."""

    shown: list[str]
    errors: list[str]
    status: int
    files: dict[str, str]


@dataclass(frozen=True)
class Program:
    """One side of a pair, ready to run."""

    source: str
    argv: tuple[str, ...] = ()
    stdin: str = ""
    # Files the program finds in its directory, by relative path.
    files: tuple[tuple[str, str | bytes], ...] = ()


class _PythonShows(ast.NodeTransformer):
    """Print the value itself where the program printed a form of it.

    The probe takes the `repr` on its own, so `print(repr(x))` shows `x`, and
    `print(*xs)` shows `list(xs)`, which `list(xs).print()` writes in POOP.
    """

    def visit_Call(self, node: ast.Call) -> ast.AST:
        self.generic_visit(node)
        if isinstance(node.func, ast.Name) and node.func.id == "print":
            node.args = [self._value(argument) for argument in node.args]
        return node

    def _value(self, argument: ast.expr) -> ast.expr:
        match argument:
            case ast.Call(func=ast.Name("repr"), args=[value]):
                return value
            case ast.Starred(value):
                return ast.Call(ast.Name("list", ast.Load()), [value], [])
            case _:
                return argument


class _PoopShows(ast.NodeTransformer):
    """Send every value a program prints to the probe instead.

    `(a, b).print()` is how a recipe writes `print(a, b)`, so a tuple or a list
    written in place shows its elements one by one.
    """

    def visit_Call(self, node: ast.Call) -> ast.AST:
        self.generic_visit(node)
        if not (isinstance(node.func, ast.Attribute) and node.func.attr == "print"):
            return node
        value = node.func.value
        match value:
            case ast.Call(func=ast.Attribute(receiver, "repr"), args=[]):
                value = receiver
        keywords = [keyword for keyword in node.keywords if keyword.arg == "file"]
        if isinstance(value, ast.Tuple | ast.List):
            return ast.Tuple(
                [_shown(each, keywords) for each in value.elts], ast.Load()
            )
        return _shown(value, keywords)


def _shown(value: ast.expr, keywords: list[ast.keyword]) -> ast.Call:
    probe = ast.Call(ast.Name("ParityProbe", ast.Load()), [], [])
    return ast.Call(ast.Attribute(probe, "show", ast.Load()), [value], keywords)


def echoed(source: str, *, poop: bool) -> str:
    """`source` printing what each of its statements answered.

    A fragment of a program prints nothing: it is `3 in xs`, or `y = -x`. So a
    bare expression is printed, and so is each name an assignment has bound.
    """

    def printed(text: str) -> str:
        return f"({text}).print()" if poop else f"print({text})"

    lines = []
    for statement in ast.parse(source).body:
        text = ast.unparse(statement)
        match statement:
            case ast.Expr():
                lines.append(printed(text))
            case ast.Assign(targets=[target]):
                lines.append(text)
                lines += [
                    printed(name.id)
                    for name in ast.walk(target)
                    if isinstance(name, ast.Name)
                ]
            case _:
                lines.append(text)
    return "\n".join(lines)


def python_source(source: str) -> str:
    """The Python program as it runs: the probe, then the program."""
    return _PYTHON_PROBE + ast.unparse(_PythonShows().visit(ast.parse(source)))


def poop_source(source: str) -> str:
    """The POOP program as it runs: the probe, then the program."""
    tree = ast.fix_missing_locations(_PoopShows().visit(ast.parse(source)))
    return _POOP_PROBE + ast.unparse(tree)


def _environment(home: Path) -> dict[str, str]:
    """What both sides read of the world: the same clock, language and hashes."""
    return {
        "HOME": str(home),
        "PATH": os.environ.get("PATH", ""),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "TZ": "UTC",
        "USER": "ana",
        "PYTHONHASHSEED": "0",
    }


def _prepare(program: Program, source: str, place: Path) -> Path:
    """Lay out `place` for a run and answer the program's directory in it."""
    work = place / "work"
    work.mkdir(parents=True)
    (place / "prog.py").write_text(source, encoding="utf-8")
    (place / "stdin").write_text(program.stdin, encoding="utf-8")
    for name, content in program.files:
        path = work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode() if isinstance(content, str) else content)
        # `netrc` refuses a file of passwords that others may read.
        path.chmod(0o600)
    return work


def as_text(data: bytes) -> str:
    """A file's content as it is compared.

    An archive carries the time it was made, so only its name is.
    """
    return "<binary>" if b"\0" in data else data.decode(errors="backslashreplace")


def _outcome(place: Path, status: int) -> Outcome:
    work = place / "work"

    def lines(name: str) -> list[str]:
        text = (place / name).read_text(encoding="utf-8", errors="backslashreplace")
        # The two sides run in different directories, and that is no difference.
        return _ADDRESS.sub("0x…", text.replace(str(place), "<place>")).splitlines()

    return Outcome(
        shown=lines("stdout"),
        errors=lines("stderr"),
        status=status,
        files={
            str(path.relative_to(work)): as_text(path.read_bytes())
            for path in sorted(work.rglob("*"))
            if path.is_file()
        },
    )


def run_python(program: Program, place: Path) -> Outcome:
    """`program` run by the Python that runs this suite."""
    work = _prepare(program, python_source(program.source), place)
    with (
        (place / "stdin").open("rb") as stdin,
        (place / "stdout").open("wb") as out,
        (place / "stderr").open("wb") as err,
    ):
        done = subprocess.run(  # noqa: S603 — the suite's own program
            [sys.executable, "../prog.py", *program.argv],
            cwd=work,
            env=_environment(work),
            stdin=stdin,
            stdout=out,
            stderr=err,
            timeout=_TIMEOUT,
            check=False,
            # No terminal: a password is read from the standard input given.
            start_new_session=True,
        )
    return _outcome(place, done.returncode)


class PoopRunner:
    """A process that has imported POOP, and forks once per program.

    Importing POOP costs forty times what starting Python does, and there is a
    program per recipe. The fork then goes through `poop`'s own command line,
    so what runs is what `poop prog.py` runs.
    """

    def __enter__(self) -> Self:
        self._process = subprocess.Popen(
            [sys.executable, "-m", "tests._parity"],
            cwd=REPO_ROOT,
            env=os.environ | {"PYTHONHASHSEED": "0"},
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        return self

    def __exit__(self, *_exc: object) -> None:
        # Its standard input closed, the process ends.
        self._process.communicate()

    def run(self, program: Program, place: Path) -> Outcome:
        """`program` run as `poop prog.py` in `place`."""
        work = _prepare(program, poop_source(program.source), place)
        request = {
            "place": str(place),
            "argv": ["../prog.py", *program.argv],
            "env": _environment(work),
        }
        stdin = cast("IO[str]", self._process.stdin)
        stdin.write(json.dumps(request) + "\n")
        stdin.flush()
        answer = cast("IO[str]", self._process.stdout).readline()
        return _outcome(place, int(answer))


def _become(request: dict[str, object]) -> None:
    """Turn this fork into the `poop` process `request` describes."""
    import signal  # noqa: PLC0415 — only a fork reads it
    import time  # noqa: PLC0415

    os.setsid()
    place = str(request["place"])
    os.chdir(f"{place}/work")
    os.environ.clear()
    os.environ.update(cast("dict[str, str]", request["env"]))
    time.tzset()
    new = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    for target, name, flags in (
        (0, "stdin", os.O_RDONLY),
        (1, "stdout", new),
        (2, "stderr", new),
    ):
        opened = os.open(f"{place}/{name}", flags, 0o600)
        os.dup2(opened, target)
        os.close(opened)
    sys.argv = ["poop", *cast("list[str]", request["argv"])]
    signal.alarm(_TIMEOUT)


def _serve() -> None:
    import gc  # noqa: PLC0415 — the runner's process alone

    from poop.cli import entry_point  # noqa: PLC0415

    # An empty program loads what the command line imports on its first use, and
    # `freeze` keeps a fork's collector off the parent's objects: a fork then
    # takes a fifth of the time.
    sys.argv = ["poop", "-c", ""]
    with suppress(SystemExit):
        entry_point()
    gc.freeze()
    for line in sys.stdin:
        child = os.fork()
        if child == 0:
            _become(json.loads(line))
            entry_point()
            return
        _, status = os.waitpid(child, 0)
        print(os.waitstatus_to_exitcode(status), flush=True)  # noqa: T201


if __name__ == "__main__":
    _serve()
