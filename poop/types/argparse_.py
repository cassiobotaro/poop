"""`Argparse`, the injected class that mirrors Python's `argparse` module.

Built as `Statistics` is
(`doc/adr/0143-argparse-is-an-injected-class-mirroring-the-argparse-module.md`):
its classes, `ArgumentParser`, `Namespace` and `Action`, its exceptions and its
constants are attributes of the class. A parser reads the arguments the
program was started with, which `poop app.py a b` hands it.

Each POOP parser wraps a native one. What crosses into `argparse` (defaults,
choices, constants) crosses as natives, so `argparse` compares and formats
them as Python's would; what comes back (a namespace's values) crosses back
as POOP values. A `type` is any block or class a program can call: it gets the
argument as a `str` and answers the value.

A usage error and `--help` end the program as they end a Python one: the
message is printed and the program stops with `argparse`'s status (2 and 0).
With `exit_on_error=False` a parse error is raised as `Argparse.ArgumentError`
instead, which `Try` catches.
"""

import argparse
import enum
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import counted_as
from poop.types._bridge import _to_poop, to_poop, to_python
from poop.types._error_fields import built, copied
from poop.types._filelike import filelike
from poop.types._hooked import begun, past
from poop.types._live import LentWalk, lent, live
from poop.types._message import article
from poop.types._mixin import _Mixin
from poop.types._raised import mirrored_value_error
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unequal import overrides, unequal
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.exceptions import PoopExcMeta, module_mirror
from poop.types.file import File
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass


def _kind(value: object) -> str:
    return article(type(value).__name__)


# `argparse.ArgumentError` and `ArgumentTypeError` are `Exception`s; their
# mirrors are built under `Exception`'s, as `Statistics.StatisticsError` is
# under `ValueError`'s, and are reached as attributes of `Argparse`.
def _native_error(argument: object, message: object) -> argparse.ArgumentError:
    """The native one: the argument it is about is an `Action`, or none."""
    if not (_is_absent(argument) or isinstance(argument, Action)):
        raise mirrors.TypeError(
            f"#ArgumentError's argument must be an Action, got {_kind(argument)}"
        )
    return argparse.ArgumentError(
        None if _is_absent(argument) else argument._native,
        cast("str", to_python(message)),
    )


ArgumentError = module_mirror(
    argparse.ArgumentError,
    "Exception",
    built(argparse.ArgumentError, "argument_name", build=_native_error),
)
ArgumentTypeError = module_mirror(argparse.ArgumentTypeError, "Exception")


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    """`fn`'s answer, with `argparse`'s refusals raised as their mirrors.

    `argparse`'s sentences name the argument, never a call (`argument n:
    invalid int value: 'x'`, `conflicting option string: --name`), so they
    pass through unchanged (ADR 38). An `ArgumentError` becomes the mirror
    with its whole sentence, the argument's name included.
    """
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        # `isinstance(exc, mirrors.ValueError)` holds for a native too, since
        # `PoopExcMeta` matches a mirror's native twin; a mirror is told by
        # its metaclass.
        if isinstance(type(exc), PoopExcMeta):
            raise
        if isinstance(exc, argparse.ArgumentError):
            raise copied(ArgumentError, exc) from None
        if isinstance(exc, ValueError):
            raise mirrored_value_error(exc) from None
        if isinstance(exc, TypeError):
            raise mirrors.TypeError(str(exc)) from None
        raise


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _optional_text(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else _text(value, selector, role)


def _texts(value: object, selector: str, role: str) -> list[str]:
    """A list of `str`, as `parse_args` takes the arguments to parse."""
    if isinstance(value, Iterable) and not isinstance(value, Str):
        return [_text(item, selector, role) for item in value]
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a list of strs, got {_kind(value)}"
    )


def _file(value: object, selector: str) -> object:
    if _is_absent(value):
        return None
    if isinstance(value, File):
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(f"#{selector}'s file must be a file, got {_kind(value)}")


# --- the classes a program names but never builds -----------------------------


def _marker(name: str, native: type, doc: str, base: type = Object) -> type:
    """A class a program passes to `argparse` by name and never builds."""

    def __new__(_cls: type, *_args: object, **_kwargs: object) -> Never:  # noqa: N807 — the constructor it refuses
        raise mirrors.TypeError(
            f"{name} is passed to argparse, never built — "
            f"as in {_EXAMPLES.get(name, 'ArgumentParser(formatter_class=Argparse.' + name + ')')}"
        )

    cls: type = type(Object)(
        name,
        (base,),
        {"__slots__": (), "__new__": __new__, "__doc__": doc, "_native": native},
        name=name,
    )
    _MARKERS[cls] = native
    return cls


_MARKERS: dict[type, type] = {}
_EXAMPLES = {
    "BooleanOptionalAction": (
        'add_argument("--color", action=Argparse.BooleanOptionalAction)'
    ),
}

BooleanOptionalAction = _marker(
    "BooleanOptionalAction",
    argparse.BooleanOptionalAction,
    "The action that adds `--flag` and `--no-flag`.",
)
HelpFormatter = _marker(
    "HelpFormatter", argparse.HelpFormatter, "The default help layout."
)
RawDescriptionHelpFormatter = _marker(
    "RawDescriptionHelpFormatter",
    argparse.RawDescriptionHelpFormatter,
    "Help that keeps the description's and epilog's own line breaks.",
    HelpFormatter,
)
RawTextHelpFormatter = _marker(
    "RawTextHelpFormatter",
    argparse.RawTextHelpFormatter,
    "Help that keeps every text's own line breaks.",
    RawDescriptionHelpFormatter,
)
ArgumentDefaultsHelpFormatter = _marker(
    "ArgumentDefaultsHelpFormatter",
    argparse.ArgumentDefaultsHelpFormatter,
    "Help that shows each argument's default.",
    HelpFormatter,
)
MetavarTypeHelpFormatter = _marker(
    "MetavarTypeHelpFormatter",
    argparse.MetavarTypeHelpFormatter,
    "Help that names each argument by its type.",
    HelpFormatter,
)


def _formatter_class(value: object) -> type:
    if _is_absent(value):
        return argparse.HelpFormatter
    native = _MARKERS.get(value) if isinstance(value, type) else None
    if native is None or not issubclass(native, argparse.HelpFormatter):
        raise mirrors.TypeError(
            "#ArgumentParser's formatter_class must be one of Argparse's help "
            f"formatters, got {_kind(value)}"
        )
    return native


# --- add_argument -------------------------------------------------------------


def _type_name(value: object) -> str:
    """The name `argparse` gives a type in `invalid int value: 'x'`."""
    if isinstance(value, type):
        return value.__name__
    return "block"


def _native_type(value: object) -> object:
    """A type as `argparse` calls it: a block or class called with a `str`."""
    if isinstance(value, str):  # pragma: no cover — programs pass a Str, never a str
        # A name `register` gave, which POOP has no way to add to.
        return value
    if not callable(value):
        raise mirrors.TypeError(
            f"#add_argument's type must be a block or a class, got {_kind(value)}"
        )

    def convert(text: str) -> object:
        return lent(value(Str(text)))

    convert.__name__ = _type_name(value)
    cast("Any", convert)._poop = value
    return convert


def _action(value: object) -> object:
    if isinstance(value, type) and value in _MARKERS:
        return _MARKERS[value]
    return _text(value, "add_argument", "action")


def _choices(value: object) -> Any:  # noqa: ANN401 — whatever `argparse` looks in
    """What `argparse` looks a value up in: it only asks `in` and walks it."""
    if isinstance(value, (List, Tuple)) and any(
        type(choice).__module__ == "__main__" for choice in value._items
    ):
        # A choice of a program's own class compares with POOP's objects.
        return LentWalk(value)
    if isinstance(value, enum.EnumType):
        # Its members are POOP's, as the value `type` built is.
        return LentWalk(value)
    given = lent(value)
    own = given is value and not isinstance(value, type)
    if own and any(hasattr(type(value), s) for s in ("__contains__", "__iter__")):
        return LentWalk(cast("Iterable[object]", value))
    return given


_ARGUMENT_KEYWORDS: dict[str, Callable[[object], object]] = {
    "action": _action,
    "nargs": to_python,
    "const": lent,
    "default": lent,
    "type": _native_type,
    "choices": _choices,
    "required": bool,
    "help": lambda value: _text(value, "add_argument", "help"),
    "metavar": to_python,
    "dest": lambda value: _text(value, "add_argument", "dest"),
    "version": lambda value: _text(value, "add_argument", "version"),
    "deprecated": bool,
}


def _argument(
    names: tuple[object, ...], given: dict[str, object]
) -> tuple[list[str], dict[str, object]]:
    action = given.get("action")
    own = isinstance(action, type) and issubclass(action, Action)
    natives: dict[str, object] = {}
    for name, value in given.items():
        if own and name == "action":
            natives[name] = _builder(action, given)
        elif name not in _ARGUMENT_KEYWORDS:
            if not own:
                raise mirrors.TypeError(f"#add_argument has no setting named {name}")
            # A program's action names keywords of its own, and `argparse`
            # hands it every one it does not read itself.
            natives[name] = value
        elif not _is_absent(value) or name in {"default", "const"}:
            natives[name] = _ARGUMENT_KEYWORDS[name](value)
    return [_text(name, "add_argument", "name") for name in names], natives


def _builder(
    action: type[Action], given: dict[str, object]
) -> Callable[..., argparse.Action]:
    """`action` as `argparse` builds it: called with the settings it worked out.

    A setting the program wrote is handed over as written. `dest` and
    `option_strings` are `argparse`'s to work out.
    """

    def build(**settings: object) -> argparse.Action:
        built = action(
            **{
                name: given[name] if name in given else live(value)
                for name, value in settings.items()
            }
        )
        return built._native

    return build


def _setting(name: str, crossing: Callable[[object], object]) -> property:
    """An action's setting, read and assigned as Python's is."""

    def read(self: Action) -> object:
        return live(getattr(self._native, name))

    def write(self: Action, value: object) -> None:
        setattr(self._native, name, crossing(value))

    return property(read, write)


class _ActionShim(argparse.Action):
    """The native action `argparse` runs, sent on to the program's own."""

    _poop: Action

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values: object,
        option_string: str | None = None,
    ) -> None:
        self._poop(
            cast("Any", parser)._poop,
            _seen_namespace(namespace),
            live(values),
            to_poop(option_string),
        )

    def format_usage(self) -> str:
        return _text(self._poop.format_usage(), "format_usage", "answer")


class Action(Object, name="Action"):
    """An argument's settings, as attributes, and what it does when it is met.

    `add_argument` answers one. A program subclasses it, writes `__call__` and
    passes the class as `action=`
    (`doc/adr/0323-a-program-s-action-is-the-one-argparse-runs.md`).
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: argparse.Action

    def __init__(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        option_strings: object,
        dest: object,
        nargs: object = None,
        const: object = None,
        default: object = None,
        type: object = None,  # noqa: A002 — `argparse`'s name
        choices: object = None,
        required: object = False,
        help: object = None,  # noqa: A002 — `argparse`'s name
        metavar: object = None,
        deprecated: object = False,
    ) -> None:
        native = _ActionShim(
            _texts(option_strings, "Action", "option_strings"),
            _text(dest, "Action", "dest"),
            nargs=cast("Any", to_python(nargs)),
            const=lent(const),
            default=lent(default),
            type=cast("Any", _optional_type(type)),
            choices=_choices(choices),
            required=bool(required),
            help=_optional_text(help, "Action", "help"),
            metavar=cast("Any", to_python(metavar)),
            deprecated=bool(deprecated),
        )
        native._poop = self
        self._native = native

    @classmethod
    def _of(cls, native: argparse.Action) -> Action:
        held = getattr(native, "_poop", None)
        if held is not None:
            return held
        action = object.__new__(cls)
        action._native = native
        cast("Any", native)._poop = action
        return action

    def __call__(
        self,
        parser: object,  # noqa: ARG002 — what an override is handed
        namespace: object,  # noqa: ARG002
        values: object,  # noqa: ARG002
        option_string: object = none,  # noqa: ARG002
    ) -> object:
        raise mirrors.NotImplementedError(
            f"{type(self).__name__} does nothing when its argument is met — "
            "a subclass defines the call"
        )

    def format_usage(self) -> Str:
        return Str(argparse.Action.format_usage(self._native))

    option_strings = _setting(
        "option_strings", lambda value: _texts(value, "Action", "option_strings")
    )
    dest = _setting("dest", lambda value: _text(value, "Action", "dest"))
    nargs = _setting("nargs", to_python)
    const = _setting("const", lent)
    default = _setting("default", lent)
    choices = _setting("choices", _choices)
    required = _setting("required", bool)
    help = _setting("help", lambda value: _optional_text(value, "Action", "help"))
    metavar = _setting("metavar", to_python)
    deprecated = _setting("deprecated", bool)

    @property
    def type(self) -> object:
        native = self._native.type
        return none if native is None else getattr(native, "_poop", to_poop(native))

    @type.setter
    def type(self, value: object) -> None:
        self._native.type = cast("Any", _optional_type(value))

    def __str__(self) -> str:
        native = self._native
        return (
            f"{type(self).__name__}(option_strings={native.option_strings!r}, "
            f"dest={native.dest!r})"
        )

    def __repr__(self) -> str:
        return str(self)


counted_as(Action, BooleanOptionalAction)
# An `ArgumentError` holds the one it is about in its `args`.
_to_poop.register(argparse.Action, Action._of)


def _optional_type(value: object) -> object:
    return None if _is_absent(value) else _native_type(value)


class _Container(_Mixin, name="ActionsContainer"):
    """`add_argument`, shared by a parser and its groups as `argparse` shares it."""

    __slots__ = ("__weakref__",)

    _native: Any

    def add_argument(self, *name_or_flags: object, **kwargs: object) -> Action:
        names, natives = _argument(name_or_flags, kwargs)
        return Action._of(_answer(past(self._native).add_argument, *names, **natives))

    def add_mutually_exclusive_group(
        self, *, required: object = None
    ) -> MutuallyExclusiveGroup:
        return MutuallyExclusiveGroup._of(
            self._native.add_mutually_exclusive_group(
                required=False if _is_absent(required) else bool(required)
            )
        )


@final
class ArgumentGroup(_Container, Object, name="ArgumentGroup"):
    """A titled section of the help: `p.add_argument_group("output")`."""

    __slots__ = ("_native",)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            'ArgumentGroup has no constructor — a parser answers one, as in p.add_argument_group("output")'
        )

    @classmethod
    def _of(cls, native: object) -> ArgumentGroup:
        group = object.__new__(cls)
        group._native = native
        return group

    @property
    def title(self) -> object:
        return to_poop(self._native.title)

    @property
    def description(self) -> object:
        return to_poop(self._native.description)

    def __str__(self) -> str:
        return f"ArgumentGroup({self._native.title!r})"

    def __repr__(self) -> str:
        return str(self)


@final
class MutuallyExclusiveGroup(Object, name="MutuallyExclusiveGroup"):
    """Arguments of which at most one is given: `p.add_mutually_exclusive_group()`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "MutuallyExclusiveGroup has no constructor — a parser answers one, "
            "as in p.add_mutually_exclusive_group()"
        )

    @classmethod
    def _of(cls, native: object) -> MutuallyExclusiveGroup:
        group = object.__new__(cls)
        group._native = native
        return group

    def add_argument(self, *name_or_flags: object, **kwargs: object) -> Action:
        names, natives = _argument(name_or_flags, kwargs)
        return Action._of(_answer(past(self._native).add_argument, *names, **natives))

    @property
    def required(self) -> Boolean:
        return to_boolean(self._native.required)

    @required.setter
    def required(self, value: object) -> None:
        self._native.required = bool(value)

    def __str__(self) -> str:
        return f"MutuallyExclusiveGroup(required={self._native.required})"

    def __repr__(self) -> str:
        return str(self)


# --- Namespace ----------------------------------------------------------------


class Namespace(Object, name="Namespace"):
    """What `parse_args` answers: each argument's value as an attribute."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: argparse.Namespace

    def __init__(self, **kwargs: object) -> None:
        object.__setattr__(
            self,
            "_native",
            argparse.Namespace(**{k: lent(v) for k, v in kwargs.items()}),
        )

    @classmethod
    def _of(cls, native: argparse.Namespace) -> Namespace:
        namespace = object.__new__(cls)
        object.__setattr__(namespace, "_native", native)
        return namespace

    def __getattribute__(self, name: str) -> object:
        # An argument is the program's under any name: `--format` and `--dir`
        # stand in front of the messages every object answers.
        if not name.startswith("_"):
            values = vars(object.__getattribute__(self, "_native"))
            if name in values:
                return live(values[name])
        return object.__getattribute__(self, name)

    def __getattr__(self, name: str) -> object:
        if name.startswith("_"):
            raise AttributeError(name)
        raise mirrors.AttributeError(f"Namespace has no argument named {name}")

    def __setattr__(self, name: str, value: object) -> None:
        if name.startswith("_"):
            raise mirrors.AttributeError(
                f"Namespace cannot hold {name} — an argument's name starts with a letter"
            )
        setattr(self._native, name, lent(value))

    def includes(self, key: object) -> Boolean:
        """Whether an argument has the name: `"format" in args`."""
        return to_boolean(to_python(key) in vars(self._native))

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, Namespace):
            return unequal(other)
        return to_boolean(self._native == other._native)

    def __hash__(self) -> int:
        raise mirrors.TypeError("unhashable type: 'Namespace'")

    def __str__(self) -> str:
        held = {key: live(value) for key, value in vars(self._native).items()}
        shown = [
            f"{key}={value!r}" for key, value in held.items() if key.isidentifier()
        ]
        # A name no keyword could spell, such as `in-file`, is shown in a dict.
        if spread := {k: value for k, value in held.items() if not k.isidentifier()}:
            shown.append(f"**{spread!r}")
        return f"{type(self).__name__}({', '.join(shown)})"

    def __repr__(self) -> str:
        return str(self)


class _Held(argparse.Namespace):
    """An object of the program's own, its attributes set as `argparse` sets them.

    What it holds is what the program's class or the object says, and not the
    messages every POOP object answers: an argument may be called `name`.
    """

    def __init__(self, poop: object) -> None:
        object.__setattr__(self, "_poop", poop)

    def __getattr__(self, name: str) -> object:
        poop = object.__getattribute__(self, "_poop")
        if name.startswith("_") or not overrides(poop, name):
            raise AttributeError(name)
        return lent(getattr(poop, name))

    def __setattr__(self, name: str, value: object) -> None:
        # `argparse` keeps the arguments it did not know under a name of its own.
        if name.startswith("_"):
            object.__setattr__(self, name, value)
        else:
            setattr(object.__getattribute__(self, "_poop"), name, live(value))


def _seen_namespace(native: argparse.Namespace) -> object:
    """What the program reads: the object it gave, or a `Namespace`."""
    held = vars(native).get("_poop") if isinstance(native, _Held) else None
    return Namespace._of(native) if held is None else held


def _namespace(value: object) -> argparse.Namespace | None:
    if _is_absent(value):
        return None
    if isinstance(value, Namespace):
        return value._native
    if type(value).__module__ == "__main__":
        return _Held(value)
    raise mirrors.TypeError(
        f"#parse_args's namespace must be a Namespace, got {_kind(value)}"
    )


# --- ArgumentParser -----------------------------------------------------------


def _parents(value: object) -> list[argparse.ArgumentParser]:
    if _is_absent(value):
        return []
    if isinstance(value, Iterable) and not isinstance(value, Str):
        parents = list(value)
        if all(isinstance(parent, ArgumentParser) for parent in parents):
            return [cast("ArgumentParser", parent)._native for parent in parents]
    raise mirrors.TypeError(
        f"#ArgumentParser's parents must be a list of parsers, got {_kind(value)}"
    )


def _parser_setting(name: str) -> property:
    """A parser's text setting, read and assigned as Python's is."""

    def read(self: ArgumentParser) -> object:
        return to_poop(getattr(self._native, name))

    def write(self: ArgumentParser, value: object) -> None:
        setattr(self._native, name, _optional_text(value, "ArgumentParser", name))

    return property(read, write)


def _flag(name: str) -> property:
    def read(self: ArgumentParser) -> Boolean:
        return to_boolean(bool(getattr(self._native, name)))

    return property(read)


def _namespace_and_rest(answered: object, selector: str) -> tuple[object, list[str]]:
    """What a program's `parse_known_args` answered, as `argparse` unpacks it."""
    if isinstance(answered, Tuple) and len(answered) == 2:
        namespace, rest = answered
        return _namespace(namespace), _texts(rest, selector, "rest")
    raise mirrors.TypeError(
        f"#{selector} must answer a (Namespace, list) tuple, got {_kind(answered)}"
    )


# How each message a native parser sends itself reads to a program that writes
# its own: what it is handed, and what `argparse` makes of its answer. The help
# is asked for with a formatter, which Python too leaves out for an override
# that takes none.
def _error(parser: ArgumentParser, message: str) -> None:
    parser.error(Str(message))


def _exit(parser: ArgumentParser, status: object = 0, message: object = None) -> None:
    parser.exit(to_poop(status), to_poop(message))


def _format_help(parser: ArgumentParser, **_formatter: object) -> object:
    return to_python(parser.format_help())


def _format_usage(parser: ArgumentParser, **_formatter: object) -> object:
    return to_python(parser.format_usage())


def _print_help(parser: ArgumentParser, file: Any = None) -> None:  # noqa: ANN401 — Python's file
    parser.print_help(none if file is None else File._of(file, binary=False))


def _print_usage(parser: ArgumentParser, file: Any = None) -> None:  # noqa: ANN401 — Python's file
    parser.print_usage(none if file is None else File._of(file, binary=False))


def _convert_arg_line_to_args(parser: ArgumentParser, line: str) -> list[str]:
    selector = "convert_arg_line_to_args"
    return _texts(parser.convert_arg_line_to_args(Str(line)), selector, "answer")


def _parser(name: str) -> Callable[..., object]:
    def parse(
        parser: ArgumentParser,
        args: list[str] | None = None,
        namespace: argparse.Namespace | None = None,
    ) -> object:
        answered = getattr(parser, name)(
            to_poop(args), none if namespace is None else _seen_namespace(namespace)
        )
        return _namespace_and_rest(answered, name)

    return parse


def _add_argument(parser: ArgumentParser, *names: str, **settings: object) -> object:
    """`--help`, which making a parser adds."""
    given = {name: to_poop(value) for name, value in settings.items()}
    return parser.add_argument(*map(Str, names), **given)._native


def _add_argument_group(parser: ArgumentParser, *headed: object) -> object:
    """The two groups every parser is made with."""
    return cast("Any", parser).add_argument_group(*map(to_poop, headed))._native


_HOOKS: dict[str, Callable[..., object]] = {
    "add_argument": _add_argument,
    "add_argument_group": _add_argument_group,
    "error": _error,
    "exit": _exit,
    "format_help": _format_help,
    "format_usage": _format_usage,
    "print_help": _print_help,
    "print_usage": _print_usage,
    "convert_arg_line_to_args": _convert_arg_line_to_args,
    "parse_known_args": _parser("parse_known_args"),
    "parse_known_intermixed_args": _parser("parse_known_intermixed_args"),
}


class ArgumentParser(_Container, Object, name="ArgumentParser"):
    """The program's command line: `Argparse.ArgumentParser(description="…")`."""

    __slots__ = ("_native",)

    _native: argparse.ArgumentParser

    def __init__(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        prog: Str | None = None,
        usage: Str | None = None,
        description: Str | None = None,
        epilog: Str | None = None,
        parents: object = None,
        formatter_class: object = None,
        prefix_chars: Str | None = None,
        fromfile_prefix_chars: Str | None = None,
        argument_default: object = None,
        conflict_handler: Str | None = None,
        add_help: object = None,
        allow_abbrev: object = None,
        exit_on_error: object = None,
        *,
        suggest_on_error: object = None,
        color: object = None,
    ) -> None:
        _answer(
            begun(self, argparse.ArgumentParser, _HOOKS),
            prog=_optional_text(prog, "ArgumentParser", "prog"),
            usage=_optional_text(usage, "ArgumentParser", "usage"),
            description=_optional_text(description, "ArgumentParser", "description"),
            epilog=_optional_text(epilog, "ArgumentParser", "epilog"),
            parents=_parents(parents),
            formatter_class=_formatter_class(formatter_class),
            prefix_chars=_optional_text(prefix_chars, "ArgumentParser", "prefix_chars")
            or "-",
            fromfile_prefix_chars=_optional_text(
                fromfile_prefix_chars, "ArgumentParser", "fromfile_prefix_chars"
            ),
            argument_default=lent(argument_default),
            conflict_handler=_optional_text(
                conflict_handler, "ArgumentParser", "conflict_handler"
            )
            or "error",
            add_help=_flag_value(add_help),
            allow_abbrev=_flag_value(allow_abbrev),
            exit_on_error=_flag_value(exit_on_error),
            suggest_on_error=_flag_value(suggest_on_error),
            color=_flag_value(color),
        )
        # What an action the program wrote is handed.
        cast("Any", self._native)._poop = self

    def _python(self, name: str, *args: object) -> Any:  # noqa: ANN401 — the answer is the native's
        """`argparse`'s own `name`, which sends the program's overrides from there."""
        return _answer(getattr(argparse.ArgumentParser, name), self._native, *args)

    # --- building ---

    def add_argument_group(
        self,
        title: Str | None = None,
        description: Str | None = None,
        *,
        argument_default: object = MISSING,
        conflict_handler: Str | MISSING = MISSING,
    ) -> ArgumentGroup:
        given: dict[str, object] = {}
        if argument_default is not MISSING:
            given["argument_default"] = lent(argument_default)
        if conflict_handler is not MISSING:
            given["conflict_handler"] = _text(
                conflict_handler, "add_argument_group", "conflict_handler"
            )
        return ArgumentGroup._of(
            _answer(
                past(self._native).add_argument_group,
                _optional_text(title, "add_argument_group", "title"),
                _optional_text(description, "add_argument_group", "description"),
                **given,
            )
        )

    def add_subparsers(  # noqa: PLR0913 — `argparse`'s keywords
        self,
        *,
        title: Str | None = None,
        description: Str | None = None,
        prog: Str | None = None,
        parser_class: type[ArgumentParser] | NoneClass | None = None,
        dest: Str | None = None,
        required: object = None,
        help: Str | None = None,  # noqa: A002 — `argparse`'s name
        metavar: Str | None = None,
    ) -> SubParsersAction:
        builder: Any = type(self) if _is_absent(parser_class) else parser_class
        if not (isinstance(builder, type) and issubclass(builder, ArgumentParser)):
            raise mirrors.TypeError(
                "#add_subparsers's parser_class must be a class of ArgumentParser, "
                f"got {article(type(parser_class).__name__)}"
            )
        given = {
            "title": _optional_text(title, "add_subparsers", "title"),
            "description": _optional_text(description, "add_subparsers", "description"),
            "prog": _optional_text(prog, "add_subparsers", "prog"),
            "dest": _optional_text(dest, "add_subparsers", "dest"),
            "help": _optional_text(help, "add_subparsers", "help"),
            "metavar": _optional_text(metavar, "add_subparsers", "metavar"),
        }
        natives: dict[str, object] = {k: v for k, v in given.items() if v is not None}
        if not _is_absent(required):
            natives["required"] = bool(required)
        return SubParsersAction._of(
            _answer(self._native.add_subparsers, **natives), builder
        )

    def set_defaults(self, **kwargs: object) -> NoneClass:
        self._native.set_defaults(**{k: lent(v) for k, v in kwargs.items()})
        return none

    def get_default(self, dest: Str) -> object:
        return live(self._native.get_default(_text(dest, "get_default", "dest")))

    # --- parsing ---

    def _args(self, args: object, selector: str) -> list[str] | None:
        return None if _is_absent(args) else _texts(args, selector, "args")

    def parse_args(self, args: object = None, namespace: object = None) -> object:
        native = self._python(
            "parse_args",
            self._args(args, "parse_args"),
            _namespace(namespace),
        )
        return _namespace_of(native, namespace)

    def parse_known_args(self, args: object = None, namespace: object = None) -> Tuple:
        native, rest = self._python(
            "parse_known_args",
            self._args(args, "parse_known_args"),
            _namespace(namespace),
        )
        return Tuple(_namespace_of(native, namespace), List(*(Str(a) for a in rest)))

    def parse_intermixed_args(
        self, args: object = None, namespace: object = None
    ) -> object:
        native = self._python(
            "parse_intermixed_args",
            self._args(args, "parse_intermixed_args"),
            _namespace(namespace),
        )
        return _namespace_of(native, namespace)

    def parse_known_intermixed_args(
        self, args: object = None, namespace: object = None
    ) -> Tuple:
        native, rest = self._python(
            "parse_known_intermixed_args",
            self._args(args, "parse_known_intermixed_args"),
            _namespace(namespace),
        )
        return Tuple(_namespace_of(native, namespace), List(*(Str(a) for a in rest)))

    def convert_arg_line_to_args(self, arg_line: Str) -> List:
        line = _text(arg_line, "convert_arg_line_to_args", "arg_line")
        return to_poop(self._python("convert_arg_line_to_args", line))

    # --- help ---

    def format_usage(self) -> Str:
        return Str(self._python("format_usage"))

    def format_help(self) -> Str:
        return Str(self._python("format_help"))

    def print_usage(self, file: object = None) -> NoneClass:
        self._python("print_usage", _file(file, "print_usage"))
        return none

    def print_help(self, file: object = None) -> NoneClass:
        self._python("print_help", _file(file, "print_help"))
        return none

    # --- ending the program ---

    def exit(self, status: object = 0, message: object = None) -> NoneClass:
        self._python(
            "exit", to_python(status), _optional_text(message, "exit", "message")
        )
        return none

    def error(self, message: Str) -> NoneClass:
        # Prints the usage and the message to standard error and ends the
        # program with status 2, as a usage error ends a Python one, unless
        # the program's `exit` does otherwise.
        self._python("error", _text(message, "error", "message"))
        return none

    # --- settings ---

    prog = _parser_setting("prog")
    usage = _parser_setting("usage")
    description = _parser_setting("description")
    epilog = _parser_setting("epilog")
    prefix_chars = property(lambda self: Str(self._native.prefix_chars))
    fromfile_prefix_chars = property(
        lambda self: to_poop(self._native.fromfile_prefix_chars)
    )
    argument_default = property(lambda self: to_poop(self._native.argument_default))
    conflict_handler = property(lambda self: Str(self._native.conflict_handler))
    add_help = _flag("add_help")
    allow_abbrev = _flag("allow_abbrev")
    exit_on_error = _flag("exit_on_error")
    suggest_on_error = _flag("suggest_on_error")
    color = _flag("color")

    def __str__(self) -> str:
        return f"{type(self).__name__}(prog={self._native.prog!r})"

    def __repr__(self) -> str:
        return str(self)


def _flag_value(value: object) -> bool:
    return True if _is_absent(value) else bool(value)


def _namespace_of(native: argparse.Namespace, given: object) -> Any:  # noqa: ANN401 — a Namespace, or what the program gave
    return _seen_namespace(native) if _is_absent(given) else given


_PARSER_KEYWORDS = frozenset(
    {
        "prog",
        "usage",
        "description",
        "epilog",
        "parents",
        "formatter_class",
        "prefix_chars",
        "fromfile_prefix_chars",
        "argument_default",
        "conflict_handler",
        "add_help",
        "allow_abbrev",
        "exit_on_error",
        "suggest_on_error",
        "color",
    }
)


@final
class SubParsersAction(Object, name="SubParsersAction"):
    """What `add_subparsers` answers: `add_parser` builds one subcommand."""

    __slots__ = ("_native", "_parser_class")

    _native: Any
    # A subcommand's parser is of the class of the parser it belongs to, as
    # `argparse` makes it, so what that class overrides answers there too.
    _parser_class: type[ArgumentParser]

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "SubParsersAction has no constructor — a parser answers one, "
            "as in p.add_subparsers()"
        )

    @classmethod
    def _of(
        cls, native: object, parser_class: type[ArgumentParser]
    ) -> SubParsersAction:
        action = object.__new__(cls)
        action._native = native
        action._parser_class = parser_class
        cast("Any", native)._poop = action
        return action

    def add_parser(self, name: Str, **kwargs: object) -> ArgumentParser:
        natives: dict[str, object] = {}
        for key, value in kwargs.items():
            if key in {"help", "aliases", "deprecated"}:
                if not _is_absent(value):
                    natives[key] = (
                        _texts(value, "add_parser", key)
                        if key == "aliases"
                        else to_python(value)
                    )
            elif key not in _PARSER_KEYWORDS:
                raise mirrors.TypeError(f"#add_parser has no setting named {key}")
        own = {
            key: value
            for key, value in kwargs.items()
            if key in _PARSER_KEYWORDS
            and not (key in {"prog", "color"} and _is_absent(value))
        }
        built: list[ArgumentParser] = []

        def build(*, prog: str, color: bool) -> argparse.ArgumentParser:
            # `argparse` words these two after the parser the subcommand is of.
            given: Any = {"prog": Str(prog), "color": to_boolean(color), **own}
            built.append(self._parser_class(**given))
            return built[0]._native

        self._native._parser_class = build
        _answer(self._native.add_parser, _text(name, "add_parser", "name"), **natives)
        return built[0]

    @property
    def dest(self) -> object:
        return to_poop(self._native.dest)

    @property
    def required(self) -> Boolean:
        return to_boolean(self._native.required)

    @required.setter
    def required(self, value: object) -> None:
        self._native.required = bool(value)

    @property
    def choices(self) -> List:
        return List(*(Str(name) for name in self._native.choices))

    def __str__(self) -> str:
        return f"SubParsersAction(dest={self._native.dest!r})"

    def __repr__(self) -> str:
        return str(self)


# --- the module ---------------------------------------------------------------


@final
class Argparse(Object, name="Argparse"):
    """Python's `argparse`, as a class: `Argparse.ArgumentParser(prog="app")`.

    `tests/test_types/test_argparse.py` holds the class to `argparse.__all__`:
    each name is here or listed as left out, so a name a later Python adds
    fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    ArgumentParser = ArgumentParser
    Namespace = Namespace
    Action = Action
    ArgumentError = ArgumentError
    ArgumentTypeError = ArgumentTypeError
    BooleanOptionalAction = BooleanOptionalAction
    HelpFormatter = HelpFormatter
    RawDescriptionHelpFormatter = RawDescriptionHelpFormatter
    RawTextHelpFormatter = RawTextHelpFormatter
    ArgumentDefaultsHelpFormatter = ArgumentDefaultsHelpFormatter
    MetavarTypeHelpFormatter = MetavarTypeHelpFormatter

    SUPPRESS = Str(argparse.SUPPRESS)
    OPTIONAL = Str(argparse.OPTIONAL)
    ZERO_OR_MORE = Str(argparse.ZERO_OR_MORE)
    ONE_OR_MORE = Str(argparse.ONE_OR_MORE)
    PARSER = Str(argparse.PARSER)
    REMAINDER = Str(argparse.REMAINDER)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Argparse has no instances — build a parser from it, "
            'as in Argparse.ArgumentParser(prog="app")'
        )
