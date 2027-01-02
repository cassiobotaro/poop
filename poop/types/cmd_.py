"""`Cmd`, the injected class that mirrors Python's `cmd` module.

A program subclasses `Cmd.Cmd`, as in Python, and answers `do_*` methods; it
builds its own instance and sends it `cmdloop`
(`doc/adr/0197-cmd-builds-a-line-oriented-shell-from-a-program-s-class.md`).

The loop is Python's own. Each `Cmd` holds a native subclass of `cmd.Cmd`
that reads the settings (`prompt`, `intro`, `ruler`, ...) off the program's
instance and sends it the commands: `getattr(self, "do_" + name)`, which
Python's `onecmd`, `do_help` and `complete` ask, answers the program's own
`do_*`, `help_*` and `complete_*`. A hook the program's class overrides,
`default`, `emptyline`, `precmd` and the rest, is sent to the program's
instance in place of Python's.
"""

import cmd
from typing import IO, TYPE_CHECKING, Any, ClassVar, Never, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._filelike import filelike
from poop.types._raw import _faithful
from poop.types._unequal import overrides
from poop.types.boolean import to_boolean
from poop.types.file import File
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.urllib_request import _kind

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass

# What Python reads off a `Cmd` and a program's class may set.
_SETTINGS = (
    "prompt",
    "identchars",
    "ruler",
    "intro",
    "doc_leader",
    "doc_header",
    "misc_header",
    "undoc_header",
    "nohelp",
    "use_rawinput",
)

# The prefixes of the methods Python looks up by name on the line it reads.
_COMMANDS = ("do_", "help_", "complete_")

_MISSING = object()


def _names(poop: object) -> list[str]:
    """Every name on the program's class, as Python's `get_names` reads `dir`."""
    return sorted({name for klass in type(poop).__mro__ for name in vars(klass)})


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _optional_text(value: object, selector: str, role: str) -> str | None:
    raw = to_python(value)
    if raw is None:
        return None
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or none, got {_kind(value)}"
    )


def _a_file(value: object, selector: str, role: str) -> Any:  # noqa: ANN401 — a native text file
    if to_python(value) is None:
        return None
    if isinstance(value, File) and not value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a file opened as text or none, "
        f"got {_kind(value)}"
    )


def _a_list_of_str(value: object, selector: str, role: str) -> list[str]:
    raw = to_python(value)
    if isinstance(raw, list | tuple) and all(isinstance(item, str) for item in raw):
        return list(raw)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a list of strs, got {_kind(value)}"
    )


def _sent(poop: object, name: str) -> Callable[..., object]:
    """`name` as Python calls it: native arguments in, a native answer out.

    The docstring is the one the program wrote, which `do_help` prints: the
    method read off the instance is a POOP wrapper, and carries its own.
    """
    method = getattr(poop, name)

    def send(*args: object) -> object:
        return to_python(method(*map(to_poop, args)))

    held = (getattr(poop, "__dict__", {}), *map(vars, type(poop).__mro__))
    defined = next(names[name] for names in held if name in names)
    send.__doc__ = getattr(getattr(defined, "__func__", defined), "__doc__", None)
    return send


class _Queue:
    """The program's `cmdqueue`, a POOP `list` of `str`s, as Python pops it."""

    __slots__ = ("_list",)

    def __init__(self, queue: List) -> None:
        self._list = queue

    def __bool__(self) -> bool:
        return bool(self._list._items)

    def pop(self, index: int) -> str:
        return _text(self._list._items.pop(index), "cmdloop", "queued line")


class _NativeCmd(cmd.Cmd):
    """Python's loop, reading its settings off a program's `Cmd` and sending it the commands."""

    _poop: Cmd

    def __init__(
        self,
        poop: Cmd,
        completekey: str | None,
        stdin: IO[str] | None,
        stdout: IO[str] | None,
    ) -> None:
        self._poop = poop
        super().__init__(completekey or "", stdin, stdout)
        self.completekey = completekey  # ty: ignore[invalid-assignment] — Python allows None

    def __getattr__(self, name: str) -> object:
        # Python asks `getattr(self, "do_" + word)` and reads AttributeError
        # as "no such command".
        if name.startswith(_COMMANDS) and (
            name in _names(self._poop) or overrides(self._poop, name)
        ):
            return _sent(self._poop, name)
        raise AttributeError(name)

    def get_names(self) -> list[str]:
        if overrides(self._poop, "get_names"):
            return cast("list[str]", to_python(self._poop.get_names()))
        return _names(self._poop)

    @property
    def cmdqueue(self) -> _Queue:
        return _Queue(self._poop._cmdqueue)

    @cmdqueue.setter
    def cmdqueue(self, _value: object) -> None:  # ty: ignore[incompatible-property-override] — a view of the program's list
        """Python's `__init__` sets an empty list; the program's `Cmd` holds it."""

    @property
    def lastcmd(self) -> str:
        return _text(self._poop.lastcmd, "onecmd", "lastcmd")

    @lastcmd.setter
    def lastcmd(self, value: str) -> None:
        self._poop.lastcmd = Str(value)

    @property
    def intro(self) -> object:
        return to_python(self._poop.intro)

    @intro.setter
    def intro(self, value: object) -> None:
        self._poop.intro = to_poop(value)


def _setting(name: str) -> property:
    def read(native: _NativeCmd) -> object:
        return to_python(getattr(native._poop, name))

    return property(read)


for _name in _SETTINGS:
    if _name != "intro":
        setattr(_NativeCmd, _name, _setting(_name))


def _hook(name: str) -> Callable[..., object]:
    native = getattr(cmd.Cmd, name)

    def call(self: _NativeCmd, *args: object) -> object:
        if overrides(self._poop, name):
            return to_python(getattr(self._poop, name)(*map(to_poop, args)))
        return native(self, *args)

    call.__doc__ = native.__doc__
    return call


# The hooks Python calls on `self`, and a program's class may override.
_HOOKS = (
    "onecmd",
    "emptyline",
    "default",
    "precmd",
    "postcmd",
    "preloop",
    "postloop",
    "completedefault",
    "parseline",
    "columnize",
    "print_topics",
    "completenames",
    "complete_help",
)

for _name in _HOOKS:
    setattr(_NativeCmd, _name, _hook(_name))


def _do_help(self: _NativeCmd) -> Callable[..., object]:
    # `help help` prints the docstring of the one that is sent.
    if overrides(self._poop, "do_help"):
        return _sent(self._poop, "do_help")
    return cmd.Cmd.do_help.__get__(self)


_NativeCmd.do_help = property(_do_help)  # ty: ignore[invalid-assignment]


class Cmd(Object, name="Cmd"):
    """What a program subclasses to build a shell: `def do_greet(self, arg): ...`.

    `Shell().cmdloop()` reads a line, sends `do_<first word>` the rest of it,
    and stops when a command answers a true value.
    """

    __slots__ = (
        "__weakref__",
        "_cmdqueue",
        "_intro",
        "_lastcmd",
        "_native",
        "_stdin",
        "_stdout",
    )

    _kept_on_the_object: ClassVar[frozenset[str]] = frozenset(
        {"cmdqueue", "completekey", "intro", "lastcmd", "stdin", "stdout"}
    )

    _native: _NativeCmd
    _cmdqueue: List
    _lastcmd: Str
    _intro: object
    _stdin: object
    _stdout: object

    prompt: ClassVar[object] = Str(cmd.PROMPT)
    identchars: ClassVar[object] = Str(cmd.IDENTCHARS)
    ruler: ClassVar[object] = Str(cmd.Cmd.ruler)
    doc_leader: ClassVar[object] = Str(cmd.Cmd.doc_leader)
    doc_header: ClassVar[object] = Str(cmd.Cmd.doc_header)
    misc_header: ClassVar[object] = Str(cmd.Cmd.misc_header)
    undoc_header: ClassVar[object] = Str(cmd.Cmd.undoc_header)
    nohelp: ClassVar[object] = Str(cmd.Cmd.nohelp)
    use_rawinput: ClassVar[object] = to_boolean(True)

    def __init__(
        self, completekey: object = "tab", stdin: object = None, stdout: object = None
    ) -> None:
        self._cmdqueue = List()
        self._native = _NativeCmd(
            self,
            _optional_text(completekey, "Cmd", "completekey"),
            _a_file(stdin, "Cmd", "stdin"),
            _a_file(stdout, "Cmd", "stdout"),
        )
        # What the program passed is read back as itself: an `Io.StringIO` still
        # answers `getvalue`.
        native: Any = self._native
        self._stdin = (
            stdin
            if to_python(stdin) is not None
            else File._of(native.stdin, binary=False)
        )
        self._stdout = (
            stdout
            if to_python(stdout) is not None
            else File._of(native.stdout, binary=False)
        )

    # --- what Python sets on an instance ---

    @property
    def lastcmd(self) -> Str:
        return getattr(self, "_lastcmd", Str(""))

    @lastcmd.setter
    def lastcmd(self, value: object) -> None:
        self._lastcmd = Str(_text(value, "lastcmd", "value"))

    @property
    def intro(self) -> object:
        return getattr(self, "_intro", none)

    @intro.setter
    def intro(self, value: object) -> None:
        _optional_text(value, "intro", "value")
        self._intro = value

    @property
    def cmdqueue(self) -> List:
        return self._cmdqueue

    @cmdqueue.setter
    def cmdqueue(self, value: object) -> None:
        if not isinstance(value, List):
            raise mirrors.TypeError(
                f"cmdqueue must be a list of the lines to run, got {_kind(value)}"
            )
        self._cmdqueue = value

    @property
    def completekey(self) -> object:
        return to_poop(self._native.completekey)

    @property
    def stdin(self) -> object:
        return self._stdin

    @property
    def stdout(self) -> object:
        return self._stdout

    # --- the loop ---

    def cmdloop(self, intro: object = None) -> NoneClass:
        self._native.cmdloop(_optional_text(intro, "cmdloop", "intro"))
        return none

    def onecmd(self, line: object) -> object:
        return to_poop(cmd.Cmd.onecmd(self._native, _text(line, "onecmd", "line")))

    def parseline(self, line: object) -> object:
        return to_poop(
            cmd.Cmd.parseline(self._native, _text(line, "parseline", "line"))
        )

    def emptyline(self) -> object:
        return to_poop(cmd.Cmd.emptyline(self._native))

    def default(self, line: object) -> NoneClass:
        cmd.Cmd.default(self._native, _text(line, "default", "line"))
        return none

    def precmd(self, line: object) -> Str:
        return Str(_text(line, "precmd", "line"))

    def postcmd(self, stop: object, line: object) -> object:
        _text(line, "postcmd", "line")
        return stop

    def preloop(self) -> NoneClass:
        return none

    def postloop(self) -> NoneClass:
        return none

    def completedefault(self, *_args: object) -> List:
        return List()

    def do_help(self, arg: object) -> NoneClass:
        'List available commands with "help" or detailed help with "help cmd".'
        cmd.Cmd.do_help(self._native, _text(arg, "do_help", "arg"))
        return none

    def columnize(self, list: object, displaywidth: object = 80) -> NoneClass:  # noqa: A002 — Python's name
        width = to_python(displaywidth)
        if not isinstance(width, int) or isinstance(width, bool):
            raise mirrors.TypeError(
                f"#columnize's displaywidth must be an int, got {_kind(displaywidth)}"
            )
        cmd.Cmd.columnize(
            self._native, _a_list_of_str(list, "columnize", "list"), width
        )
        return none

    def print_topics(
        self, header: object, cmds: object, cmdlen: object, maxcol: object
    ) -> NoneClass:
        """One heading of `help`, and the commands under it."""
        cmd.Cmd.print_topics(
            self._native,
            _text(header, "print_topics", "header"),
            _a_list_of_str(cmds, "print_topics", "cmds"),
            an_int(cmdlen, "print_topics", "cmdlen"),
            an_int(maxcol, "print_topics", "maxcol"),
        )
        return none

    def get_names(self) -> List:
        """The names `help` and the completion look for commands among."""
        return to_poop(_names(self))

    def completenames(self, text: object, *_ignored: object) -> List:
        """The commands that begin with `text`."""
        word = _text(text, "completenames", "text")
        return to_poop(cmd.Cmd.completenames(self._native, word))

    def complete_help(self, *args: object) -> List:
        """What `help` completes to: a command, or a topic."""
        words = [_text(arg, "complete_help", "text") for arg in args[:1]]
        more = [cast("Any", to_python(arg)) for arg in args[1:]]
        return to_poop(cmd.Cmd.complete_help(self._native, *words, *more))

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class CmdModule(Object, name="Cmd"):
    """Python's `cmd`, as a class: `class Shell(Cmd.Cmd)`.

    Every name in Python 3.15's `cmd.__all__`.
    `tests/test_types/test_cmd.py` holds the class to it.
    """

    __slots__ = ()

    Cmd = Cmd

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Cmd has no instances — subclass its Cmd, as in class Shell(Cmd.Cmd)"
        )


del _name
