"""A plain value in a program's class body does what it does in Python (ADR 339).

`terminator = ""` in a `StreamHandler` of the program's is what the handler
ends a record with. Python may also keep the object's own in front of it, as a
`TextWrapper` does its `width`. Each attribute Python has on the class or on an
object made with nothing given is written here in a class body of each
language, and an object of the class has to answer alike in both.
"""

from typing import TYPE_CHECKING, Any

import pytest

from poop.types._bridge import to_python
from poop.types._selectors import is_message
from tests._twins import in_poop, in_python
from tests.test_overrides_reach import (
    _MADE,
    _NEVER_MADE,
    _files,
    _listening,
    _mirrors,
    _twin,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

__all__ = ["_files"]

_ARGUMENTS = {
    "Date": "C(2026, 1, 1)",
    "DateTime": "C(2026, 1, 1)",
    "Decimal": 'C("1.5")',
    "Ipaddress.IPv4Address": 'C("192.0.2.1")',
    "Ipaddress.IPv6Address": 'C("::1")',
    "String.Template": 'C("$a")',
    "Tarfile.TarInfo": 'C("a")',
    "Time": "C(1, 2)",
    "Zipfile.ZipInfo": 'C("a")',
}

# What the class is for, so a value that means nothing cannot stand there.
_SHAPES_THE_CLASS = {"String.Template"}

# A process each, for a `pid` of its own and no other number or text.
_A_PROCESS = {"Subprocess.Popen"}


# What each object has its own of, whatever its class says.
_VARIES = {
    "Tempfile.TemporaryDirectory.name",
    "Xmlrpc.client.DateTime.value",  # the second it was made in
}


def _another(value: object) -> str | None:
    """A value of the same kind as `value` and unlike it, as a program writes it."""
    if isinstance(value, bool):
        return str(not value)
    if isinstance(value, int):
        return str(int(value) + 1)
    if isinstance(value, str):
        return repr("~" if len(value) == 1 else f"{value}zz")
    return None


def _read(making: str, path: str, name: str, value: str) -> tuple[Any, Any]:
    """What an object of a class with `name = value` answers, in each language."""
    source = (
        f"class C({path}):\n    {name} = {value}\n\nmade = {making}\nread = made.{name}"
    )
    expected = in_python(source)["read"]
    return expected, to_python(in_poop(source)["read"])


def _written() -> Iterator[tuple[str, str, str, str]]:
    """Each class, how one is made, and each attribute with another value for it."""
    for path, mirror in _mirrors():
        twin = _twin(path)
        if (
            not isinstance(twin, type)
            or twin.__module__ == "builtins"
            or issubclass(twin, BaseException)
            or path in _NEVER_MADE | _SHAPES_THE_CLASS | _A_PROCESS
            or path.startswith(("Socketserver.", "Http.server.", "Xmlrpc.server."))
            or _listening(path) is not None
        ):
            continue
        making = _ARGUMENTS.get(path) or _MADE.get(path, "C()")
        try:
            made = in_python(f"class C({path}):\n    pass\n\nmade = {making}")["made"]
        except Exception:  # noqa: BLE001, S112 — one that needs what no other does
            continue
        for name in dir(made):
            if not is_message(name) or not any(name in vars(k) for k in mirror.__mro__):
                continue
            try:
                value = _another(getattr(made, name, None))
            except ValueError:  # `sentinel`, of a process that has not started
                continue
            if value is not None and f"{path}.{name}" not in _VARIES:
                yield path, making, name, value


@pytest.mark.usefixtures("_files")
def test_a_value_in_a_class_body_answers_as_python_s_does() -> None:
    differing: dict[str, tuple[object, object]] = {}
    count = 0
    for path, making, name, value in list(_written()):
        try:
            expected, answered = _read(making, path, name, value)
        except Exception as exc:  # noqa: BLE001 — reported with the rest
            differing[f"{path}.{name}"] = (value, repr(exc))
            continue
        count += 1
        if expected != answered:
            differing[f"{path}.{name}"] = (expected, answered)
    assert differing == {}
    # So a change to how an object is made does not empty the sweep unseen.
    assert count > 100
