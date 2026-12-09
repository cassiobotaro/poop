import io
import pickle
import pickletools

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.pickletools_ import Pickletools

_DATA = [1, "a", (2.5, None)]


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _python_dis(indentlevel: int = 4, annotate: int = 0) -> str:
    out = io.StringIO()
    pickletools.dis(pickle.dumps(_DATA, 2), out, None, indentlevel, annotate)
    return out.getvalue()


def test_pickletools_mirrors_every_name_of_pickletools_s_all() -> None:
    mirrored = {name for name in vars(Pickletools) if is_message(name)}
    assert mirrored == set(pickletools.__all__)


def test_pickletools_is_named_pickletools(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Pickletools.name().print()", capsys) == "Pickletools\n"


def test_pickletools_has_no_instances() -> None:
    assert (
        "TypeError: Pickletools has no instances — send its functions to the "
        "class, as in Pickletools.dis(Pickle.dumps(xs))"
    ) in _refusal("Pickletools()")


def test_pickletools_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Pickletools = 1")


def test_dis_prints_what_python_s_prints(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Pickletools.dis(Pickle.dumps([1, "a", (2.5, None)], 2))'
    assert _printed(source, capsys) == _python_dis()


def test_dis_takes_an_indent_and_annotations(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'Pickletools.dis(Pickle.dumps([1, "a", (2.5, None)], 2), None, 2, 1)'
    assert _printed(source, capsys) == _python_dis(2, 1)


def test_dis_writes_to_a_text_file(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
out = Io.StringIO()
Pickletools.dis(Pickle.dumps([1, "a", (2.5, None)], 2), out=out)
out.getvalue().print()
"""
    assert _printed(source, capsys) == _python_dis() + "\n"


def test_genops_answers_names_arguments_and_positions(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
ops = Pickletools.genops(Pickle.dumps([1, "a", (2.5, None)], 2))
ops.class_name().print()
ops.at(0).class_name().print()
ops.do(lambda op: op.print())
"""
    native = pickletools.genops(pickle.dumps(_DATA, 2))
    lines = "".join(
        f"{op.name} {'None' if arg is None else arg} {pos}\n" for op, arg, pos in native
    )
    assert _printed(source, capsys) == "list\ntuple\n" + lines


def test_optimize_answers_python_s_bytes(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
p = Pickletools.optimize(Pickle.dumps([1, "a", (2.5, None)], 2))
p.print()
Pickle.loads(p).print()
"""
    expected = pickletools.optimize(pickle.dumps(_DATA, 2))
    assert _printed(source, capsys) == f"{expected!r}\n1 a (2.5, None)\n"


@pytest.mark.parametrize("selector", ["dis", "genops", "optimize"])
def test_a_broken_pickle_is_refused_as_a_value_error(selector: str) -> None:
    assert "ValueError: pickle exhausted before seeing STOP" in _refusal(
        f'Pickletools.{selector}(b"")'
    )


@pytest.mark.parametrize("selector", ["dis", "genops", "optimize"])
def test_a_pickle_that_is_not_bytes_is_refused(selector: str) -> None:
    assert f"TypeError: #{selector} expects bytes, got a str" in _refusal(
        f'Pickletools.{selector}("x")'
    )


def test_an_out_that_is_not_a_text_file_is_refused() -> None:
    assert (
        "TypeError: #dis's out must be a file opened as text or none, got an int"
        in _refusal('Pickletools.dis(b".", 3)')
    )


def test_an_indent_that_is_not_an_int_is_refused() -> None:
    assert "TypeError: #dis's indentlevel must be an int, got a str" in _refusal(
        'Pickletools.dis(b".", None, "x")'
    )
