import array
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.array_ import Array

if TYPE_CHECKING:
    import pathlib


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_an_instance_mirrors_every_member_of_array_array() -> None:
    # A later Python's new method fails here rather than going unmirrored.
    native = {name for name in dir(array.array) if is_message(name)}
    answered = {name for klass in Array.__mro__ for name in vars(klass)}
    assert native <= {name for name in answered if is_message(name)}


def test_the_class_mirrors_every_name_of_the_array_module() -> None:
    names = {name for name in dir(array) if is_message(name)} - {"array"}
    assert names == {"ArrayType", "typecodes"}
    assert all(hasattr(Array, name) for name in names)


def test_array_is_named_as_python_names_it(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Array.name().print()", capsys) == "array\n"


def test_array_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Array = 1")


@pytest.mark.parametrize(
    ("send", "answer"),
    [
        ('Array("i", [1, 2, 3])', "array('i', [1, 2, 3])"),
        ('Array("i")', "array('i')"),
        ('Array("d", (0.5, 1))', "array('d', [0.5, 1.0])"),
        ('Array("B", b"ab")', "array('B', [97, 98])"),
        ('Array("B", bytearray(b"a"))', "array('B', [97])"),
        ('Array("w", "hey")', "array('w', 'hey')"),
        ('Array("i", Array("b", [1]))', "array('i', [1])"),
        ('Array("i", range(3))', "array('i', [0, 1, 2])"),
        ('Array("Zd", [1+2j]).at(0)', "(1+2j)"),
        ('Array("h", [1]).typecode', "h"),
        ('Array("h", [1]).itemsize', "2"),
        ("Array.typecodes.at(0)", "b"),
        ("Array.ArrayType.is_identical(Array)", "True"),
        ('Array("i", [1, 2, 3]).len()', "3"),
        ('Array("i", [1, 2, 3]).at(-1)', "3"),
        ('Array("i", [1, 2, 3]).at(0).class_name()', "int"),
        ('Array("d", [1.5]).at(0).class_name()', "float"),
        ('Array("w", "a").at(0).class_name()', "str"),
        ('Array("i", [1, 2, 3]).at_put(0, 9)', "array('i', [9, 2, 3])"),
        ('Array("i", [1, 2, 3]).slice(1, 3)', "array('i', [2, 3])"),
        ('Array("i", [1, 2, 3]).reversed()', "array('i', [3, 2, 1])"),
        ('Array("i", [3, 1, 2]).sorted()', "1 2 3"),
        ('Array("i", [1, 2, 3]).sum()', "6"),
        ('Array("i", [1, 2, 3]).max()', "3"),
        ('list(Array("i", [1, 2, 3]).map(lambda x: x * 2)).repr()', "[2, 4, 6]"),
        ('list(Array("i", [1, 2, 3]).filter(lambda x: x > 1)).repr()', "[2, 3]"),
        ('Array("i", [1, 2, 3]).reduce(0, lambda a, b: a + b)', "6"),
        ('Array("i", [1, 2, 3]).includes(2)', "True"),
        ('Array("i", [1, 2, 3]).includes("2")', "False"),
        ('Array("i", [1, 1]).count(1)', "2"),
        ('Array("i", [1, 1]).count(True)', "2"),
        ('Array("i", [1, 2, 3]).index(3)', "2"),
        ('Array("i", [1, 2, 1]).index(1, 1)', "2"),
        ('Array("i", [1, 2, 3]).iter().class_name()', "arrayiterator"),
        ('Array("i", [1, 2]).iter().next()', "1"),
        ('Array("i", [1]) + Array("i", [2])', "array('i', [1, 2])"),
        ('Array("i", [1]) * 3', "array('i', [1, 1, 1])"),
        ('2 * Array("i", [1])', "array('i', [1, 1])"),
        ('Array("i", [1]) == Array("d", [1.0])', "True"),
        ('Array("i", [1]) == [1]', "False"),
        ('Array("i", [1]) < Array("i", [2])', "True"),
        ('Array("i", [1, 2]).tolist().repr()', "[1, 2]"),
        ('Array("h", [1]).tobytes()', r"b'\x01\x00'"),
        ('Array("w", "hi").tounicode()', "hi"),
        ('Array("i", [1, 2]).buffer_info().at(1)', "2"),
        ('Array("i", [1, 2]).pop()', "2"),
        ('Array("i", [1, 2]).pop(0)', "1"),
    ],
)
def test_a_message_answers_what_array_answers(
    send: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send}).print()", capsys) == f"{answer}\n"


@pytest.mark.parametrize(
    ("change", "answer"),
    [
        ("a.append(4)", "array('i', [1, 2, 3, 4])"),
        ("a.insert(0, 0)", "array('i', [0, 1, 2, 3])"),
        ("a.extend([4, 5])", "array('i', [1, 2, 3, 4, 5])"),
        ('a.extend(Array("i", [4]))', "array('i', [1, 2, 3, 4])"),
        ("a.fromlist([4])", "array('i', [1, 2, 3, 4])"),
        ('a.frombytes(Array("i", [4]).tobytes())', "array('i', [1, 2, 3, 4])"),
        ("a.remove(2)", "array('i', [1, 3])"),
        ("a.reverse()", "array('i', [3, 2, 1])"),
        ("a.clear()", "array('i')"),
        ("a.byteswap()\na.byteswap()", "array('i', [1, 2, 3])"),
        ('a += Array("i", [4])', "array('i', [1, 2, 3, 4])"),
        ("a *= 2", "array('i', [1, 2, 3, 1, 2, 3])"),
        ("a.sort()", "array('i', [1, 2, 3])")
        if False
        else ("a.do(lambda x: x)", "array('i', [1, 2, 3])"),
    ],
)
def test_a_mutator_changes_the_array_in_place(
    change: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f'a = Array("i", [1, 2, 3])\n{change}\na.print()'
    assert _printed(source, capsys) == f"{answer}\n"


def test_fromunicode_appends_characters(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'a = Array("w", "a")\na.fromunicode("bc")\na.tounicode().print()'
    assert _printed(source, capsys) == "abc\n"


def test_an_array_round_trips_through_a_binary_file(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "data.bin"
    source = (
        f"p = Path({str(target)!r})\n"
        'With(lambda: p.open("wb")).do(lambda f: Array("h", [1, 2, 3]).tofile(f))\n'
        'a = Array("h")\n'
        'With(lambda: p.open("rb")).do(lambda f: a.fromfile(f, 2))\n'
        "a.print()\n"
        'Try(lambda: With(lambda: p.open("rb")).do(lambda f: a.fromfile(f, 9))).except_(\n'
        "    EOFError, lambda e: e.message().print()\n"
        ").run()\n"
        "a.print()"
    )
    assert _printed(source, capsys) == (
        "array('h', [1, 2])\n"
        "#fromfile read fewer than 9 items — the file ended\n"
        "array('h', [1, 2, 1, 2, 3])\n"
    )


@pytest.mark.parametrize(
    ("source", "sentence"),
    [
        ("Array(5)", "TypeError: #Array expects a typecode as a str, got an int"),
        ('Array("x")', "ValueError: bad typecode (must be b, B, u, w, h, H, i, I, l"),
        ('Array("i", 5)', "TypeError: #Array expects a collection, got an int"),
        (
            'Array("i", ["a"])',
            "TypeError: #Array expects an int for an array of typecode 'i', got a str",
        ),
        (
            'Array("i").append("x")',
            "TypeError: #append expects an int for an array of typecode 'i', got a str",
        ),
        (
            'Array("d").append("x")',
            "TypeError: #append expects an int or a float for an array of typecode "
            "'d', got a str",
        ),
        (
            'Array("Zd").append("x")',
            "TypeError: #append expects a number for an array of typecode 'Zd', "
            "got a str",
        ),
        (
            'Array("w").append(1)',
            "TypeError: #append expects a str of one character for an array of "
            "typecode 'w', got an int",
        ),
        (
            'Array("i", [1]).at_put(0, 1.5)',
            "TypeError: #at_put expects an int for an array of typecode 'i', "
            "got a float",
        ),
        ('Array("b", [300])', "OverflowError: signed char is greater than maximum"),
        (
            'Array("i").pop()',
            "IndexError: array has no element to remove — it is empty",
        ),
        (
            'Array("i", [1]).pop(5)',
            "IndexError: array has no element at 5 — it has 1 element",
        ),
        ('Array("i", [1]).at(5)', "IndexError: array has no element at 5"),
        ('Array("i", [1]).index(9)', "ValueError: array has no element equal to 9"),
        ('Array("i", [1]).remove(9)', "ValueError: array has no element equal to 9"),
        (
            'Array("i").tounicode()',
            "ValueError: #tounicode is answered by an array of typecode 'u' or 'w' "
            "only, got typecode 'i'",
        ),
        (
            'Array("i").fromunicode("a")',
            "ValueError: #fromunicode is answered by an array of typecode 'u' or 'w' "
            "only, got typecode 'i'",
        ),
        (
            'Array("w").fromunicode(1)',
            "TypeError: #fromunicode expects a str, got an int",
        ),
        (
            'Array("i").fromlist((1,))',
            "TypeError: #fromlist expects a list, got a tuple",
        ),
        ('Array("i").frombytes("a")', "TypeError: #frombytes expects bytes, got a str"),
        (
            'Array("i").frombytes(b"abc")',
            "ValueError: bytes length not a multiple of item size",
        ),
        (
            'Array("i").extend(Array("d"))',
            "TypeError: can only extend with array of same kind",
        ),
        ('Array("i").extend(5)', "TypeError: #extend expects a collection, got an int"),
        (
            'Array("i") + Array("d")',
            "TypeError: bad argument type for built-in operation",
        ),
        ('Array("i") + [1]', "TypeError: array does not understand #+ with a list"),
        (
            'Array("i").tofile(5)',
            "TypeError: #tofile expects a file opened as bytes, got an int",
        ),
        ('Array("i").typecode = "d"', "AttributeError"),
        ('Array("i") * "x"', "TypeError: array does not understand #* with a str"),
        (
            'a = Array("i")\na += [1]',
            "TypeError: array does not understand #+= with a list",
        ),
        (
            'a = Array("i")\na *= "x"',
            "TypeError: array does not understand #*= with a str",
        ),
    ],
)
def test_a_refusal_is_worded_for_the_message(source: str, sentence: str) -> None:
    assert sentence in _refusal(source)


def test_fromfile_refuses_a_text_file(tmp_path: pathlib.Path) -> None:
    target = tmp_path / "text.txt"
    target.write_text("ab")
    source = (
        f"p = Path({str(target)!r})\n"
        'With(lambda: p.open()).do(lambda f: Array("i").fromfile(f, 1))'
    )
    assert (
        "TypeError: #fromfile expects a file opened as bytes, got a File"
        in _refusal(source)
    )


def test_fromfile_refuses_a_negative_count(tmp_path: pathlib.Path) -> None:
    target = tmp_path / "data.bin"
    target.write_bytes(b"ab")
    source = (
        f"p = Path({str(target)!r})\n"
        'With(lambda: p.open("rb")).do(lambda f: Array("h").fromfile(f, -1))'
    )
    assert "ValueError: n cannot be negative" in _refusal(source)


def test_an_array_is_not_repeated_in_place_by_a_str() -> None:
    with pytest.raises(ExecutionError, match=r"array does not understand #\*="):
        Interpreter().run_source('a = Array("i", [1])\na *= "x"')


def test_extend_keeps_what_came_before_a_failure(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
xs = Array("i", [1])
xs.extend([5, 5].iter().filter(lambda n: xs.includes(n).not_()))
xs.print()
Try(lambda: xs.extend([2, "a", 3])).except_(TypeError, lambda e: None).run()
xs.print()
"""
    assert _printed(source, capsys) == "array('i', [1, 5])\narray('i', [1, 5, 2])\n"
