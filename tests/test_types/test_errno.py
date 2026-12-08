import errno

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._bridge import to_python
from poop.types._selectors import is_message
from poop.types.dict import Dict
from poop.types.errno_ import Errno
from poop.types.int import Int


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_errno_mirrors_every_public_name_of_errno() -> None:
    mirrored = {name for name in vars(Errno) if is_message(name)}
    assert mirrored == {name for name in dir(errno) if not name.startswith("_")}


def test_every_code_is_an_int_equal_to_errno_s() -> None:
    for name in dir(errno):
        if name.startswith("E"):
            code = getattr(Errno, name)
            assert type(code) is Int
            assert to_python(code) == getattr(errno, name)


def test_errorcode_is_a_dict_of_errno_s_names() -> None:
    assert type(Errno.errorcode) is Dict
    assert to_python(Errno.errorcode) == errno.errorcode


def test_errno_is_named_errno(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Errno.name().print()", capsys) == "Errno\n"


def test_errno_has_no_instances() -> None:
    assert (
        "TypeError: Errno has no instances — read its codes from the class, "
        "as in Errno.ENOENT"
    ) in _refusal("Errno()")


def test_errno_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Errno = 1")


def test_a_code_and_its_name_are_read_from_the_class(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Errno.ENOENT.print()
Errno.errorcode.at(Errno.EACCES).print()
Errno.errorcode.get(Errno.ENOENT).print()
"""
    assert _printed(source, capsys) == (
        f"{errno.ENOENT}\n{errno.errorcode[errno.EACCES]}\nENOENT\n"
    )


def test_an_unknown_code_does_not_understand() -> None:
    assert "Errno does not understand #ENOPE" in _refusal("Errno.ENOPE")
