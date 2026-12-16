"""`Subprocess`, the injected class that mirrors Python's `subprocess`.

Built as `Platform` is (`doc/adr/0194-subprocess-runs-other-programs-from-a-list-of-words.md`,
amended by `doc/adr/0222-subprocess-runs-a-command-line-a-shell-and-popen.md`):
every name of `subprocess.__all__` is a message or an attribute of the class.
A program is named by a list of words or by a `str`, and `shell=True` hands
the line to `/bin/sh`, as in Python. `Popen` is a POOP object over the native
process, whose pipes are `File`s. Programs run with no sandbox, as the disk
and the network are reached (ADRs 111 and 139).
"""

import inspect
import re
import subprocess
import sys
from typing import IO, TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._message import article
from poop.types._network import copied, mirror_of
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.base64_ import _flag
from poop.types.block import Block
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.path_ import answer as on_disk
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    import io
    import pathlib
    from collections.abc import Callable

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


def _popen_parameters(  # noqa: PLR0913, PLR0917 — `Popen`'s own parameters, bound by name
    args: object,
    bufsize: object = None,
    executable: object = None,
    stdin: object = None,
    stdout: object = None,
    stderr: object = None,
    preexec_fn: object = None,
    close_fds: object = None,
    shell: object = None,
    cwd: object = None,
    env: object = None,
    universal_newlines: object = None,
    startupinfo: object = None,
    creationflags: object = None,
    restore_signals: object = None,
    start_new_session: object = None,
    pass_fds: object = None,
    *,
    user: object = None,
    group: object = None,
    extra_groups: object = None,
    encoding: object = None,
    errors: object = None,
    text: object = None,
    umask: object = None,
    pipesize: object = None,
    process_group: object = None,
) -> None:
    """`subprocess.Popen`'s parameters, in its order, to bind a call against.

    `run`, `call`, `check_call` and `check_output` hand their positional
    arguments and the keywords they do not name to `Popen`, as Python's do.
    """


_POPEN = inspect.signature(_popen_parameters)

_CALL = re.compile(r"^\w+\(\): ")

type Word = str | bytes | pathlib.PurePath


def _word(value: object) -> Word | None:
    if isinstance(value, PurePath):
        return value._native
    raw = _faithful(value)
    return raw if isinstance(raw, str | bytes) else None


def _args(value: object, selector: str) -> Word | list[Word]:
    """The command: a `str`, a `bytes` or a path, or a list or tuple of them.

    A lone `str` is a program's name, or the whole line when `shell` is true,
    as in Python.
    """
    word = _word(value)
    if word is not None:
        return word
    if not isinstance(value, (List, Tuple)):
        raise mirrors.TypeError(
            f"#{selector}'s args must be a str or a list of strs, got {_kind(value)}"
        )
    words: list[Word] = []
    for item in value:
        word = _word(item)
        if word is None:
            raise mirrors.TypeError(
                f"#{selector}'s args must be a str or a list of strs, "
                f"got {_kind(item)} among them"
            )
        words.append(word)
    return words


def _a_flag(value: object, selector: str, role: str) -> bool:
    return _flag(value, selector, role)


def _an_optional_flag(value: object, selector: str, role: str) -> bool | None:
    return None if _is_absent(value) else _flag(value, selector, role)


def _an_int(value: object, selector: str, role: str) -> int:
    raw = _faithful(value)
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be an int, got {_kind(value)}")


def _an_optional_int(value: object, selector: str, role: str) -> int | None:
    return None if _is_absent(value) else _an_int(value, selector, role)


def _an_optional_str(value: object, selector: str, role: str) -> str | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _a_place(value: object, selector: str, role: str) -> Word | None:
    if _is_absent(value):
        return None
    word = _word(value)
    if word is not None:
        return word
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a path, got {_kind(value)}"
    )


def _a_stream(value: object, selector: str, role: str) -> int | io.IOBase | None:
    """`PIPE`, `STDOUT`, `DEVNULL`, a descriptor, a `File`, or none."""
    if _is_absent(value):
        return None
    if isinstance(value, File):
        return value._file
    raw = _faithful(value)
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be none, an int or a file, got {_kind(value)}"
    )


def _a_hook(value: object, selector: str, role: str) -> Callable[[], object] | None:
    """A block the child runs before the program, as `preexec_fn` is."""
    if _is_absent(value):
        return None
    if isinstance(value, Block):
        return value
    raise mirrors.TypeError(f"#{selector}'s {role} must be a block, got {_kind(value)}")


def _an_env(value: object, selector: str, role: str) -> dict[Any, Any] | None:
    if _is_absent(value):
        return None
    native = to_python(value)
    if isinstance(native, dict) and all(
        isinstance(k, str | bytes) and isinstance(v, str | bytes)
        for k, v in native.items()
    ):
        return native
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a dict of strs to strs, got {_kind(value)}"
    )


def _ints(value: object, selector: str, role: str) -> tuple[int, ...]:
    if isinstance(value, (List, Tuple)):
        fds = [r for r in map(_faithful, value) if isinstance(r, int)]
        if len(fds) == len(value) and not any(isinstance(r, bool) for r in fds):
            return tuple(fds)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a list of ints, got {_kind(value)}"
    )


def _an_id(value: object, selector: str, role: str) -> str | int | None:
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, str | int) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or an int, got {_kind(value)}"
    )


def _ids(value: object, selector: str, role: str) -> list[str | int] | None:
    if _is_absent(value):
        return None
    if isinstance(value, (List, Tuple)):
        ids = [r for r in map(_faithful, value) if isinstance(r, str | int)]
        if len(ids) == len(value) and not any(isinstance(r, bool) for r in ids):
            return ids
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a list of strs or ints, got {_kind(value)}"
    )


def _as_is(value: object, _selector: str, _role: str) -> object:
    """`startupinfo`, which `subprocess` refuses on POSIX unless it is none."""
    return None if _is_absent(value) else to_python(value)


_CONVERTERS: dict[str, Callable[[object, str, str], object]] = {
    "bufsize": _an_int,
    "executable": _a_place,
    "stdin": _a_stream,
    "stdout": _a_stream,
    "stderr": _a_stream,
    "preexec_fn": _a_hook,
    "close_fds": _a_flag,
    "shell": _a_flag,
    "cwd": _a_place,
    "env": _an_env,
    "universal_newlines": _an_optional_flag,
    "startupinfo": _as_is,
    "creationflags": _an_int,
    "restore_signals": _a_flag,
    "start_new_session": _a_flag,
    "pass_fds": _ints,
    "user": _an_id,
    "group": _an_id,
    "extra_groups": _ids,
    "encoding": _an_optional_str,
    "errors": _an_optional_str,
    "text": _an_optional_flag,
    "umask": _an_int,
    "pipesize": _an_int,
    "process_group": _an_optional_int,
}


def _options(
    selector: str, popenargs: tuple[object, ...], kwargs: dict[str, object]
) -> tuple[object, dict[str, Any]]:
    """The command as the program wrote it, and `Popen`'s natives by name.

    Only the parameters the program passed are handed on, so the rest keep
    `subprocess`'s own defaults.
    """
    try:
        bound = _POPEN.bind(*popenargs, **kwargs)
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(f"Subprocess.{selector}() {exc}") from None
    supplied = dict(bound.arguments)
    command = supplied.pop("args")
    natives: dict[str, Any] = {"args": _args(command, selector)}
    for name, value in supplied.items():
        natives[name] = _CONVERTERS[name](value, selector, name)
    return command, natives


def _text_mode(natives: dict[str, Any]) -> bool:
    """Whether the pipes carry `str`s: `text`, `encoding`, `errors` or `universal_newlines`."""
    return any(
        natives.get(name)
        for name in ("text", "universal_newlines", "encoding", "errors")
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


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with `subprocess`'s failures raised as their mirrors.

    POOP's own output is flushed first, so what the program printed before
    precedes what a child prints to the same terminal or file. A program that
    cannot be found is `OSError`'s mirror, as the disk raises it.
    """
    sys.stdout.flush()
    sys.stderr.flush()
    try:
        return on_disk(fn, *args, **kwargs)
    except subprocess.SubprocessError as exc:
        reraise_programs_own(exc)
        raise copied(mirror_of(_ERRORS, exc) or SubprocessError, exc) from None
    except KeyError as exc:
        # A `user` or a group that is not on the system: `pwd` and `grp` name
        # the C call, `getpwnam(): name not found: 'nobody2'`, which is
        # worded without it.
        reraise_programs_own(exc)
        raise mirrors.KeyError(_CALL.sub("", str(exc.args[0]))) from None


def _pipe(native: IO[Any] | None, text: bool) -> File | NoneClass:
    return (
        none if native is None else File._of(cast("io.IOBase", native), binary=not text)
    )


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
class Popen(Object, name="Popen"):
    """A running program: `Subprocess.Popen(["cat"], stdin=Subprocess.PIPE)`.

    A POOP object over `subprocess.Popen`: its pipes are `File`s, `bytes` or
    `str`s as the program asked, and `returncode` is none until it has ended.
    It is a context manager for `With`, which closes the pipes and waits.
    """

    __slots__ = ("_args", "_native", "_stderr", "_stdin", "_stdout", "_text")

    def __init__(self, *popenargs: object, **kwargs: object) -> None:
        self._args, natives = _options("Popen", popenargs, kwargs)
        self._text = _text_mode(natives)
        self._native: subprocess.Popen[Any] = _answer(subprocess.Popen, **natives)
        self._stdin = _pipe(self._native.stdin, self._text)
        self._stdout = _pipe(self._native.stdout, self._text)
        self._stderr = _pipe(self._native.stderr, self._text)

    @property
    def args(self) -> object:
        return self._args

    @property
    def pid(self) -> Int:
        return Int(self._native.pid)

    @property
    def returncode(self) -> Int | NoneClass:
        code = self._native.returncode
        return none if code is None else Int(code)

    @property
    def stdin(self) -> File | NoneClass:
        return self._stdin

    @property
    def stdout(self) -> File | NoneClass:
        return self._stdout

    @property
    def stderr(self) -> File | NoneClass:
        return self._stderr

    @property
    def text_mode(self) -> object:
        return to_poop(self._text)

    @property
    def universal_newlines(self) -> object:
        return to_poop(self._text)

    @property
    def encoding(self) -> object:
        return to_poop(cast("Any", self._native).encoding)

    @property
    def errors(self) -> object:
        return to_poop(cast("Any", self._native).errors)

    def poll(self) -> Int | NoneClass:
        """The exit status if the program has ended, none if it still runs."""
        _answer(self._native.poll)
        return self.returncode

    def wait(self, timeout: object = None) -> Int:
        return Int(_answer(self._native.wait, _timeout(timeout, "wait")))

    def communicate(self, input: object = None, timeout: object = None) -> Tuple:  # noqa: A002 — Python's own name
        """Send `input`, read both pipes to their end, wait, and answer `(out, err)`."""
        out, err = _answer(
            self._native.communicate,
            _input(input, self._text, "communicate"),
            _timeout(timeout, "communicate"),
        )
        return Tuple(to_poop(out), to_poop(err))

    def send_signal(self, sig: object) -> NoneClass:
        _answer(self._native.send_signal, _an_int(sig, "send_signal", "sig"))
        return none

    def terminate(self) -> NoneClass:
        _answer(self._native.terminate)
        return none

    def kill(self) -> NoneClass:
        _answer(self._native.kill)
        return none

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        _answer(self._native.__exit__, None, None, None)

    def __str__(self) -> str:
        return f"<Popen: returncode: {self.returncode!r} args: {self._args!r}>"

    def __repr__(self) -> str:
        return str(self)


@final
class Subprocess(Object, name="Subprocess"):
    """Python's `subprocess`, as a class: `Subprocess.run(["ls", "-l"])`.

    Every name of `subprocess.__all__`: the five functions that run a program
    to its end, the two that read a line through the shell, `Popen` and its
    three constants, `CompletedProcess` and the three exceptions.
    `tests/test_types/test_subprocess.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    PIPE = Int(subprocess.PIPE)
    STDOUT = Int(subprocess.STDOUT)
    DEVNULL = Int(subprocess.DEVNULL)
    Popen = Popen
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
    def run(
        *popenargs: object,
        input: object = None,  # noqa: A002 — Python's own name
        capture_output: Flag = False,
        timeout: object = None,
        check: Flag = False,
        **kwargs: object,
    ) -> CompletedProcess:
        command, natives = _options("run", popenargs, kwargs)
        done = _answer(
            subprocess.run,
            input=_input(input, _text_mode(natives), "run"),
            capture_output=_flag(capture_output, "run", "capture_output"),
            timeout=_timeout(timeout, "run"),
            check=_flag(check, "run", "check"),
            **natives,
        )
        return CompletedProcess(
            command,
            Int(done.returncode),
            to_poop(done.stdout),
            to_poop(done.stderr),
        )

    @staticmethod
    def call(*popenargs: object, timeout: object = None, **kwargs: object) -> Int:
        _, natives = _options("call", popenargs, kwargs)
        return Int(
            _answer(subprocess.call, timeout=_timeout(timeout, "call"), **natives)
        )

    @staticmethod
    def check_call(*popenargs: object, timeout: object = None, **kwargs: object) -> Int:
        _, natives = _options("check_call", popenargs, kwargs)
        return Int(
            _answer(
                subprocess.check_call,
                timeout=_timeout(timeout, "check_call"),
                **natives,
            )
        )

    @staticmethod
    def check_output(
        *popenargs: object,
        input: object = None,  # noqa: A002 — Python's own name
        timeout: object = None,
        **kwargs: object,
    ) -> object:
        _, natives = _options("check_output", popenargs, kwargs)
        return to_poop(
            _answer(
                subprocess.check_output,
                input=_input(input, _text_mode(natives), "check_output"),
                timeout=_timeout(timeout, "check_output"),
                **natives,
            )
        )

    @staticmethod
    def getoutput(
        cmd: object, *, encoding: object = None, errors: object = None
    ) -> object:
        """What the shell's line printed, its last newline cut, as a `str`."""
        return to_poop(
            _answer(
                subprocess.getoutput,
                _args(cmd, "getoutput"),
                encoding=_an_optional_str(encoding, "getoutput", "encoding"),
                errors=_an_optional_str(errors, "getoutput", "errors"),
            )
        )

    @staticmethod
    def getstatusoutput(
        cmd: object, *, encoding: object = None, errors: object = None
    ) -> Tuple:
        """`(status, output)` of the shell's line, as `getoutput` reads it."""
        status, output = _answer(
            subprocess.getstatusoutput,
            _args(cmd, "getstatusoutput"),
            encoding=_an_optional_str(encoding, "getstatusoutput", "encoding"),
            errors=_an_optional_str(errors, "getstatusoutput", "errors"),
        )
        return Tuple(Int(status), to_poop(output))
