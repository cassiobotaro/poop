"""`Subprocess`, the injected class that mirrors part of Python's `subprocess`.

Built as `Platform` is
(`doc/adr/0277-subprocess-runs-other-programs-from-a-list-of-words.md`):
`run` and `check_output` are messages of the class, under `subprocess`'s names
and with the parameters ADR 277 keeps, and `CompletedProcess` and the three
exceptions are attributes. A program is named by a list of words, never by a
line a shell reads, and runs with no sandbox, as the disk and the network are
reached (ADRs 111 and 172).
"""

import subprocess
import sys
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._message import article
from poop.types._network import copied, mirror_of
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.base64_ import _flag
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.path_ import answer as on_disk
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    import pathlib

    from poop.types.boolean import Boolean
    from poop.types.exceptions import Mirror
    from poop.types.none import NoneClass

    type Flag = Boolean | bool


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _field(name: str, stored: str | None = None) -> Any:  # noqa: ANN401 — a property, for `module_mirror`'s namespace
    """A field `subprocess` sets in `__init__`, answered as a POOP value.

    `stdout` is stored as `output`, as Python's own property reads it.
    """

    def read(self: BaseException) -> object:
        return to_poop(vars(self).get(stored or name))

    read.__name__ = name
    return property(read)


def _called_process_error_str(self: BaseException) -> str:
    """Python's sentence, `Command '['false']' returned non-zero exit status 1.`.

    Read off a native copy: the mirror's fields answer POOP values, and
    Python's `__str__` compares the code with `<`.
    """
    raw = vars(self)
    return str(subprocess.CalledProcessError(raw["returncode"], raw["cmd"]))


def _timeout_expired_str(self: BaseException) -> str:
    raw = vars(self)
    return str(subprocess.TimeoutExpired(raw["cmd"], raw["timeout"]))


SubprocessError = module_mirror(subprocess.SubprocessError, "Exception")
CalledProcessError = module_mirror(
    subprocess.CalledProcessError,
    SubprocessError,
    {
        "returncode": _field("returncode"),
        "cmd": _field("cmd"),
        "output": _field("output"),
        "stdout": _field("stdout", "output"),
        "stderr": _field("stderr"),
        "__str__": _called_process_error_str,
    },
)
TimeoutExpired = module_mirror(
    subprocess.TimeoutExpired,
    SubprocessError,
    {
        "cmd": _field("cmd"),
        "timeout": _field("timeout"),
        "output": _field("output"),
        "stdout": _field("stdout", "output"),
        "stderr": _field("stderr"),
        "__str__": _timeout_expired_str,
    },
)

_ERRORS: dict[type, type[Mirror]] = {
    subprocess.CalledProcessError: CalledProcessError,
    subprocess.TimeoutExpired: TimeoutExpired,
    subprocess.SubprocessError: SubprocessError,
}


def _words(value: object, selector: str) -> list[str | pathlib.PurePath]:
    """The program and its arguments, one word each, or POOP's refusal.

    A `str` is refused: Python reads a lone `str` as the name of a program with
    no arguments, and a reader who writes `"ls -l"` means a command line, which
    only a shell would split. `Shlex.split` splits one into words.
    """
    if not isinstance(value, (List, Tuple)):
        hint = (
            " — split a command line with Shlex.split"
            if isinstance(_faithful(value), str)
            else ""
        )
        raise mirrors.TypeError(
            f"#{selector}'s args must be a list of strs, got {_kind(value)}{hint}"
        )
    words: list[str | pathlib.PurePath] = []
    for word in value:
        if isinstance(word, PurePath):
            words.append(word._native)
            continue
        raw = _faithful(word)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                f"#{selector}'s args must be a list of strs, "
                f"got {_kind(word)} among them"
            )
        words.append(raw)
    if not words:
        raise mirrors.ValueError(f"#{selector}'s args must name a program")
    return words


def _no_shell(value: object, selector: str) -> None:
    if _flag(value, selector, "shell"):
        raise mirrors.ValueError(
            f"#{selector}'s shell must be False — POOP runs a program from a "
            "list of words, never a line a shell reads"
        )


def _input(value: object, text: bool, selector: str) -> str | bytes | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    wanted = str if text else bytes
    if isinstance(raw, wanted):
        return raw
    expected = "a str, since text is True" if text else "a bytes, since text is False"
    raise mirrors.TypeError(
        f"#{selector}'s input must be {expected}, got {_kind(value)}"
    )


def _timeout(value: object, selector: str) -> float | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, int | float) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s timeout must be a number, got {_kind(value)}"
    )


def _cwd(value: object, selector: str) -> str | pathlib.PurePath | None:
    if _is_absent(value):
        return None
    if isinstance(value, PurePath):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s cwd must be a str or a path, got {_kind(value)}"
    )


def _env(value: object, selector: str) -> dict[str, str] | None:
    if _is_absent(value):
        return None
    native = to_python(value)
    if isinstance(native, dict) and all(
        isinstance(k, str) and isinstance(v, str) for k, v in native.items()
    ):
        return native
    raise mirrors.TypeError(
        f"#{selector}'s env must be a dict of strs to strs, got {_kind(value)}"
    )


def _ran(
    selector: str,
    args: object,
    **kwargs: Any,  # noqa: ANN401 — `run`'s own parameters
) -> subprocess.CompletedProcess[Any]:
    """`subprocess.run`'s answer, with its failures raised as their mirrors.

    POOP's own output is flushed first, so what the program printed before
    precedes what the child prints to the same terminal or file.
    """
    sys.stdout.flush()
    sys.stderr.flush()
    try:
        return on_disk(subprocess.run, _words(args, selector), **kwargs)
    except subprocess.SubprocessError as exc:
        raise copied(mirror_of(_ERRORS, exc) or SubprocessError, exc) from None


@final
class CompletedProcess(Object, name="CompletedProcess"):
    """What `Subprocess.run` answers: the words, the exit status and the output.

    `stdout` and `stderr` are none unless `capture_output` was true, `bytes`
    unless `text` was true.
    """

    __slots__ = ("_args", "_returncode", "_stderr", "_stdout")

    def __init__(
        self,
        args: object,
        returncode: object,
        stdout: object = None,
        stderr: object = None,
    ) -> None:
        if not isinstance(_faithful(returncode), int) or isinstance(
            _faithful(returncode), bool
        ):
            raise mirrors.TypeError(
                "#CompletedProcess's returncode must be an int, "
                f"got {_kind(returncode)}"
            )
        self._args = args
        self._returncode = returncode
        self._stdout = none if stdout is None else stdout
        self._stderr = none if stderr is None else stderr

    @property
    def args(self) -> object:
        return self._args

    @property
    def returncode(self) -> object:
        return self._returncode

    @property
    def stdout(self) -> object:
        return self._stdout

    @property
    def stderr(self) -> object:
        return self._stderr

    def check_returncode(self) -> NoneClass:
        """Raise `CalledProcessError` if the program did not exit with 0."""
        code = _faithful(self._returncode)
        if code:
            # The fields cross back as the natives `subprocess` holds.
            native: Any = subprocess.CalledProcessError
            exc = native(
                code,
                to_python(self._args),
                to_python(self._stdout),
                to_python(self._stderr),
            )
            raise copied(CalledProcessError, exc)
        return none

    def __str__(self) -> str:
        fields = [f"args={self._args!r}", f"returncode={self._returncode!r}"]
        if self._stdout is not none:
            fields.append(f"stdout={self._stdout!r}")
        if self._stderr is not none:
            fields.append(f"stderr={self._stderr!r}")
        return f"CompletedProcess({', '.join(fields)})"

    def __repr__(self) -> str:
        return str(self)


@final
class Subprocess(Object, name="Subprocess"):
    """Python's `subprocess`, as a class: `Subprocess.run(["ls", "-l"])`.

    `run` and `check_output`, with `CompletedProcess` and the three exceptions
    as attributes. `tests/test_types/test_subprocess.py` holds the class to
    `subprocess.__all__`, less what ADR 277 leaves out, so a name a later
    Python adds fails the suite instead of going unmirrored or unmentioned.
    """

    __slots__ = ()

    CompletedProcess = CompletedProcess
    SubprocessError = SubprocessError
    CalledProcessError = CalledProcessError
    TimeoutExpired = TimeoutExpired

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Subprocess has no instances — send its functions to the class, "
            'as in Subprocess.run(["ls", "-l"])'
        )

    @staticmethod
    def run(  # noqa: PLR0913 — Python's own parameters
        args: object,
        *,
        input: object = None,  # noqa: A002 — Python's own name
        capture_output: Flag = False,
        timeout: object = None,
        check: Flag = False,
        cwd: object = None,
        env: object = None,
        text: Flag = False,
        shell: Flag = False,
    ) -> CompletedProcess:
        _no_shell(shell, "run")
        as_text = _flag(text, "run", "text")
        done = _ran(
            "run",
            args,
            input=_input(input, as_text, "run"),
            capture_output=_flag(capture_output, "run", "capture_output"),
            timeout=_timeout(timeout, "run"),
            check=_flag(check, "run", "check"),
            cwd=_cwd(cwd, "run"),
            env=_env(env, "run"),
            text=as_text,
        )
        return CompletedProcess(
            args,
            Int(done.returncode),
            to_poop(done.stdout),
            to_poop(done.stderr),
        )

    @staticmethod
    def check_output(  # noqa: PLR0913 — Python's own parameters
        args: object,
        *,
        input: object = None,  # noqa: A002 — Python's own name
        timeout: object = None,
        cwd: object = None,
        env: object = None,
        text: Flag = False,
        shell: Flag = False,
    ) -> object:
        _no_shell(shell, "check_output")
        as_text = _flag(text, "check_output", "text")
        done = _ran(
            "check_output",
            args,
            input=_input(input, as_text, "check_output"),
            stdout=subprocess.PIPE,
            timeout=_timeout(timeout, "check_output"),
            check=True,
            cwd=_cwd(cwd, "check_output"),
            env=_env(env, "check_output"),
            text=as_text,
        )
        return to_poop(done.stdout)
