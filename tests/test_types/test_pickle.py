import argparse
import ast
import collections
import io
import pickle
import pickletools
import subprocess
import sys
import zoneinfo

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types import pickle_
from poop.types._selectors import is_message
from poop.types.pickle_ import Pickle, UnpicklingError

# Out-of-band buffers, which no POOP value hands out (ADR 168).
_LEFT_OUT = {"PickleBuffer"}

_OPCODES = [name for name in pickle.__all__ if isinstance(getattr(pickle, name), bytes)]

_POINT = """
class Point(object):
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def sum(self):
        return self.x + self.y
"""


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(
    kind: str, send: str, capsys: pytest.CaptureFixture[str], program: str = ""
) -> str:
    return _printed(
        program
        + f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_pickle_mirrors_pickle_s_all_but_the_buffers() -> None:
    mirrored = {name for name in vars(Pickle) if is_message(name)}
    assert mirrored == set(pickle.__all__) - _LEFT_OUT


def test_pickle_is_named_pickle(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Pickle.name().print()", capsys) == "Pickle\n"


def test_pickle_has_no_instances() -> None:
    assert (
        "TypeError: Pickle has no instances — send its functions to the "
        "class, as in Pickle.dumps(xs)"
    ) in _refusal("Pickle()")


def test_pickle_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Pickle = 1")


@pytest.mark.parametrize("name", _OPCODES)
def test_an_opcode_is_what_pickle_holds(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Pickle.{name}.print()", capsys) == (
        f"{getattr(pickle, name)!r}\n"
    )


def test_the_protocols_are_pickle_s(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _printed(
            "Pickle.HIGHEST_PROTOCOL.print()\nPickle.DEFAULT_PROTOCOL.print()", capsys
        )
        == f"{pickle.HIGHEST_PROTOCOL}\n{pickle.DEFAULT_PROTOCOL}\n"
    )


@pytest.mark.parametrize(
    ("source", "native"),
    [
        ("[1, 'a', b'b', 2.5, None, True]", [1, "a", b"b", 2.5, None, True]),
        ("{'k': (1, 2)}", {"k": (1, 2)}),
        ("{1, 2}", {1, 2}),
        ("frozenset([1])", frozenset([1])),
        ("bytearray(b'x')", bytearray(b"x")),
        ("1 + 2j", 1 + 2j),
    ],
)
def test_dumps_writes_what_python_writes_for_the_twin(
    source: str, native: object, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Pickle.dumps({source}).print()", capsys) == (
        f"{pickle.dumps(native)!r}\n"
    )


@pytest.mark.parametrize(
    "source",
    [
        "[1, 'a', b'b', 2.5, None, True, False]",
        "{'k': (1, 2), 3: [4]}",
        "{1, 2}",
        "frozenset([1])",
        "bytearray(b'x')",
        "1 + 2j",
        "Decimal('1.5')",
        "Fraction(1, 3)",
        "Date(2026, 12, 8)",
        "TimeDelta(days=1)",
        "DateTime(2026, 12, 8, tzinfo=ZoneInfo('UTC'))",
        "DateTime(2026, 12, 8, tzinfo=TimeZone.utc)",
    ],
)
@pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
def test_loads_rebuilds_what_dumps_wrote(
    source: str, protocol: int, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _printed(
            f"x = {source}\n"
            f"y = Pickle.loads(Pickle.dumps(x, {protocol}))\n"
            "(x == y).print()\n"
            "y.class_().is_identical(x.class_()).print()",
            capsys,
        )
        == "True\nTrue\n"
    )


@pytest.mark.parametrize("protocol", range(2, pickle.HIGHEST_PROTOCOL + 1))
def test_a_frozendict_comes_back_from_protocol_two_on(
    protocol: int, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _printed(
            f"x = frozendict({{'a': [1]}})\n(Pickle.loads(Pickle.dumps(x, {protocol})) == x)"
            ".print()",
            capsys,
        )
        == "True\n"
    )


def test_loads_reads_what_python_wrote(capsys: pytest.CaptureFixture[str]) -> None:
    data = pickle.dumps({"a": [1, (2, 3)], "b": {4}})
    assert _printed(f"Pickle.loads({data!r}).print()", capsys) == (
        "{'a': [1, (2, 3)], 'b': {4}}\n"
    )


def test_a_value_holding_itself_comes_back_holding_itself(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed(
            "xs = [1]\nxs.append(xs)\nd = {}\nd.at_put('d', d)\n"
            "ys = Pickle.loads(Pickle.dumps([xs, d]))\n"
            "ys.at(0).at(1).is_identical(ys.at(0)).print()\n"
            "ys.at(1).at('d').is_identical(ys.at(1)).print()",
            capsys,
        )
        == "True\nTrue\n"
    )


def test_a_value_shared_comes_back_shared(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _printed(
            "xs = [1]\nys = Pickle.loads(Pickle.dumps([xs, xs]))\n"
            "ys.at(0).is_identical(ys.at(1)).print()",
            capsys,
        )
        == "True\n"
    )


@pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
def test_a_program_instance_comes_back_as_its_class(
    protocol: int, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _printed(
            _POINT + f"p = Pickle.loads(Pickle.dumps(Point(1, [2]), {protocol}))\n"
            "p.class_().name().print()\np.x.print()\np.y.at(0).print()\n"
            "p.class_().is_identical(Point).print()",
            capsys,
        )
        == "Point\n1\n2\nTrue\n"
    )


def test_a_program_instance_holding_itself_comes_back_so(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed(
            _POINT + "p = Point(1, 2)\np.y = p\nq = Pickle.loads(Pickle.dumps(p))\n"
            "q.y.is_identical(q).print()",
            capsys,
        )
        == "True\n"
    )


def test_a_program_class_comes_back_as_itself(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed(
            _POINT + "Pickle.loads(Pickle.dumps(Point)).is_identical(Point).print()",
            capsys,
        )
        == "True\n"
    )


def test_a_program_instance_is_written_by_its_class_s_name_and_state(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = ast.literal_eval(
        _printed(_POINT + "Pickle.dumps(Point(1, 2)).print()", capsys)
    )
    ops = [(op.name, arg) for op, arg, _ in pickletools.genops(data)]
    assert ("SHORT_BINUNICODE", "__main__") in ops
    assert ("SHORT_BINUNICODE", "Point") in ops
    names = {"STACK_GLOBAL", "NEWOBJ", "BUILD", "BINPERSID"}
    assert [name for name, _ in ops if name in names] == [
        "STACK_GLOBAL",
        "NEWOBJ",
        "BUILD",
    ]


@pytest.mark.parametrize("protocol", [0, 2, 5])
def test_python_reads_a_program_s_pickle(
    protocol: int, capsys: pytest.CaptureFixture[str]
) -> None:
    source = _POINT + (
        "class Color(Enum):\n    RED = 1\n"
        'P = namedtuple("P", ["x", "y"])\n'
        f"Pickle.dumps([Point(1, 2), Color.RED, P(3, 4)], {protocol}).print()"
    )
    data = ast.literal_eval(_printed(source, capsys))
    script = (
        "import collections, enum, pickle, sys\n"
        "class Point:\n    pass\n"
        "class Color(enum.Enum):\n    RED = 1\n"
        'P = collections.namedtuple("P", ["x", "y"])\n'
        "point, color, p = pickle.loads(sys.stdin.buffer.read())\n"
        "print(point.x + point.y, color is Color.RED, p)\n"
    )
    read = subprocess.run(  # noqa: S603 — the interpreter itself, with a fixed script
        [sys.executable, "-I", "-c", script],
        input=data,
        capture_output=True,
        check=True,
    )
    assert read.stdout == b"3 True P(x=3, y=4)\n"


@pytest.mark.parametrize(
    ("source", "kind"),
    [
        ("lambda: 1", "block"),
        ("Counter('ab')", "Counter"),
        ("deque([1])", "deque"),
        ("Io.BytesIO()", "BytesIO"),
    ],
)
def test_dumps_refuses_what_is_no_poop_value(
    source: str, kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("Pickle.PicklingError", f"Pickle.dumps({source})", capsys) == (
        f"cannot pickle {'an' if kind[0] in 'aeiouAEIOU' else 'a'} {kind} — "
        "only POOP's values and the program's own classes are pickled\n"
    )


@pytest.mark.parametrize("source", ["Math", "int", "Io.BytesIO"])
def test_dumps_refuses_a_class_the_program_did_not_define(
    source: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert "cannot pickle the class " in _caught(
        "Pickle.PicklingError", f"Pickle.dumps({source})", capsys
    )


def test_dumps_refuses_a_program_class_over_a_builtin(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed(
        "class Stack(list):\n    pass\n"
        "Try(lambda: Pickle.dumps(Stack())).except_(Pickle.PicklingError, "
        "lambda e: e.message().print()).run()",
        capsys,
    ) == (
        "cannot pickle a Stack — only POOP's values and the program's own "
        "classes are pickled\n"
    )


@pytest.mark.parametrize(
    "value", ["zone", "DateTime(2020, 1, 1, tzinfo=zone)", "[Time(1, tzinfo=zone)]"]
)
def test_dumps_refuses_a_program_zone_alone_or_in_a_moment(
    value: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(
        'class Office(ZoneInfo):\n    pass\nzone = Office("UTC")\n'
        f"Try(lambda: Pickle.dumps({value})).except_(Pickle.PicklingError, "
        "lambda e: e.message().print()).run()",
        capsys,
    ) == (
        "cannot pickle an Office — only POOP's values and the program's own "
        "classes are pickled\n"
    )


def test_dumps_refuses_a_class_made_in_a_method(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed(
        "class Maker(object):\n"
        "    def make(self):\n"
        "        class Inner(object):\n"
        "            pass\n"
        "        return Inner\n"
        "Try(lambda: Pickle.dumps(Maker().make())).except_(Pickle.PicklingError, "
        "lambda e: e.message().print()).run()",
        capsys,
    ) == (
        "cannot pickle the class Inner — only a class the program defines at "
        "its top level is found again by name\n"
    )


# What a program defining `Point` writes for the class alone.
_POINT_CLASS = pickle.dumps("class:Point").replace(b"\x94.", b"\x94Q.")


def test_loads_refuses_a_class_the_program_does_not_define(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught("Pickle.UnpicklingError", f"Pickle.loads({_POINT_CLASS!r})", capsys)
        == "this program defines no class named Point\n"
    )


def test_loads_outside_a_program_finds_no_class() -> None:
    with pytest.raises(UnpicklingError, match="no class named Point"):
        Pickle.loads(_POINT_CLASS)


def test_the_class_written_is_found_in_the_program(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed(
            _POINT + f"Pickle.loads({_POINT_CLASS!r}).is_identical(Point).print()",
            capsys,
        )
        == "True\n"
    )


def test_loads_runs_what_the_data_calls_as_python_does(
    capfd: pytest.CaptureFixture[str],
) -> None:
    data = b"cos\nsystem\n(S'echo from the pickle'\ntR."
    Interpreter().run_source(f"Pickle.loads({data!r}).print()")
    assert capfd.readouterr().out == "from the pickle\n0\n"


@pytest.mark.parametrize(
    ("data", "answer"),
    [
        (b"cbuiltins\neval\n(S'1 + 2'\ntR.", "3"),
        (b"cbuiltins\ngetattr\n(cbuiltins\nint\nS'bit_length'\ntR(I5\ntR.", "3"),
        (b"\x80\x04\x8c\x08operator\x8c\x03add\x93K\x01K\x02\x86R.", "3"),
    ],
)
def test_loads_finds_any_global_as_python_does(
    data: bytes, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Pickle.loads({data!r}).print()", capsys) == f"{answer}\n"


@pytest.mark.parametrize(
    ("data", "what"),
    [
        (pickle.dumps(pickle.dumps), "a builtin_function_or_method"),
        (b"\x80\x04\x8c\x02os\x8c\x06system\x93.", "a builtin_function_or_method"),
        (b"ccollections\nOrderedDict\n.", "the class OrderedDict"),
        (b"cbuiltins\nset\n.", "the class set"),
        (b"cbuiltins\nValueError\n(S'x'\ntR.", "a ValueError"),
    ],
)
def test_loads_refuses_a_value_no_poop_type_twins(
    data: bytes, what: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("Pickle.UnpicklingError", f"Pickle.loads({data!r})", capsys) == (
        f"cannot load {what} — only POOP's values and the program's own "
        "classes are loaded\n"
    )


def test_loads_refuses_a_native_inside_a_list(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = pickle.dumps([1, len])
    assert "cannot load a builtin_function_or_method" in _caught(
        "Pickle.UnpicklingError", f"Pickle.loads({data!r})", capsys
    )


@pytest.mark.parametrize(
    ("data", "kind", "sentence"),
    [
        (b"cnope\nx\n.", "Exception", "No module named 'nope'"),
        (b"cos\nnope\n.", "AttributeError", "module 'os' has no attribute 'nope'"),
    ],
)
def test_a_global_python_cannot_find_fails_as_in_python(
    data: bytes, kind: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, f"Pickle.loads({data!r})", capsys) == f"{sentence}\n"


# What Python writes for `Point(1)` when its script defines `Point`.
_PYTHON_POINT = (
    b"\x80\x05\x95#\x00\x00\x00\x00\x00\x00\x00\x8c\x08__main__\x94\x8c"
    b"\x05Point\x94\x93\x94)\x81\x94}\x94\x8c\x01x\x94K\x01sb."
)


def test_python_s_pickle_of_a_main_class_loads_in_the_program(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed(_POINT + f"Pickle.loads({_PYTHON_POINT!r}).x.print()", capsys) == "1\n"
    )


def test_a_main_class_the_program_does_not_define_is_refused(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _caught("Pickle.UnpicklingError", f"Pickle.loads({_PYTHON_POINT!r})", capsys)
        == "this program defines no class named Point\n"
    )


def test_loads_refuses_a_reference_it_did_not_write(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = b"\x80\x04X\x01\x00\x00\x00xQ."
    assert (
        _caught("Pickle.UnpicklingError", f"Pickle.loads({data!r})", capsys)
        == "refused to load the reference 'x'\n"
    )


@pytest.mark.parametrize(
    "reader", ["Pickle.loads(data)", "Pickle.Unpickler(Io.BytesIO(data)).load()"]
)
def test_data_a_class_refuses_fails_as_in_python(
    reader: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # `Decimal(1, 2)`: Python's `TypeError`, never a failed dump.
    data = b"cdecimal\nDecimal\n(I1\nI2\ntR."
    assert (
        _caught("TypeError", reader.replace("data", repr(data)), capsys)
        == "optional argument must be a context\n"
    )


def test_loads_refuses_truncated_data(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _caught(
            "Pickle.UnpicklingError",
            "Pickle.loads(Pickle.dumps([1, 2]).slice(0, -3))",
            capsys,
        )
        == "pickle data was truncated\n"
    )


def test_loads_of_nothing_is_an_eof_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert _caught("EOFError", "Pickle.loads(b'')", capsys) == "Ran out of input\n"


def test_loads_refuses_bad_data(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _caught("ValueError", "Pickle.loads(b'\\x80\\x09.')", capsys)
        == "unsupported pickle protocol: 9\n"
    )


def test_dumps_refuses_a_protocol_past_the_highest(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _caught("ValueError", "Pickle.dumps(1, 9)", capsys) == (
        f"pickle protocol must be <= {pickle.HIGHEST_PROTOCOL}\n"
    )


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Pickle.dumps(1, 'x')", "#dumps's protocol must be an int, got a str"),
        (
            "Pickle.dumps(1, fix_imports='yes')",
            "#dumps's fix_imports must be a bool, got a str",
        ),
        ("Pickle.loads(1)", "#loads expects bytes, got an int"),
        (
            "Pickle.dump(1, Io.StringIO())",
            "#Pickler's file must be a file opened as bytes, got a StringIO",
        ),
        (
            "Pickle.load(Io.StringIO())",
            "#Unpickler's file must be a file opened as bytes, got a StringIO",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"


def test_loads_takes_any_encoding_python_has(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = b"S'\\x80'\np0\n."
    assert (
        _printed(f"Pickle.loads({data!r}, encoding='cp1252').print()", capsys) == "€\n"
    )


def test_loads_takes_an_encoding_and_a_handler(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = b"S'\\xe9'\np0\n."
    assert (
        _printed(
            f"Pickle.loads({data!r}, encoding='latin-1', errors='strict').print()",
            capsys,
        )
        == "é\n"
    )


def test_dump_and_load_go_through_a_file(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _printed(
            _POINT + "f = Io.BytesIO()\nPickle.dump([1, Point(2, 3)], f)\n"
            "f.seek(0)\nxs = Pickle.load(f)\nxs.at(1).sum().print()",
            capsys,
        )
        == "5\n"
    )


def test_a_pickler_names_a_value_written_twice(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed(
            "f = Io.BytesIO()\np = Pickle.Pickler(f, 4)\nxs = [1]\n"
            "p.dump(xs).print()\np.dump(xs)\nf.seek(0)\n"
            "u = Pickle.Unpickler(f)\na = u.load()\nb = u.load()\n"
            "a.is_identical(b).print()",
            capsys,
        )
        == "None\nTrue\n"
    )


def test_clear_memo_writes_a_value_anew(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _printed(
            "f = Io.BytesIO()\np = Pickle.Pickler(f)\nxs = [1]\n"
            "p.dump(xs)\np.clear_memo().print()\np.dump(xs)\nf.seek(0)\n"
            "u = Pickle.Unpickler(f, fix_imports=True, encoding='ascii', "
            "errors='strict')\n"
            "a = u.load()\nb = u.load()\na.is_identical(b).print()",
            capsys,
        )
        == "None\nFalse\n"
    )


def test_pickler_and_unpickler_print_their_kind(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert (
        _printed(
            "Pickle.Pickler(Io.BytesIO()).print()\n"
            "Pickle.Unpickler(Io.BytesIO()).print()",
            capsys,
        )
        == "<Pickler>\n<Unpickler>\n"
    )


def test_the_errors_descend_as_pickle_s_do(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        _printed(
            "Pickle.PicklingError.superclass().name().print()\n"
            "Pickle.UnpicklingError.superclass().name().print()\n"
            "Pickle.PickleError.superclass().name().print()",
            capsys,
        )
        == "PickleError\nPickleError\nException\n"
    )


def test_a_zone_no_database_holds_fails_as_in_python(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = pickle.dumps(zoneinfo.ZoneInfo("UTC")).replace(
        b"\x8c\x03UTC", b"\x8c\x03XYZ"
    )
    assert "XYZ" in _caught("KeyError", f"Pickle.loads({data!r})", capsys)


def test_loads_without_fix_imports_finds_no_python_2_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = pickle.dumps({1}, 2)
    assert (
        _caught("Exception", f"Pickle.loads({data!r}, fix_imports=False)", capsys)
        == "No module named '__builtin__'\n"
    )


# ADR 232: a global no POOP value is written as is read in a process of its
# own, so what the data calls reaches nothing of the running interpreter.


def test_data_that_runs_code_cannot_change_the_interpreter(
    capsys: pytest.CaptureFixture[str],
) -> None:
    patch = "import poop.types.int as m; m.Int.__add__ = lambda a, b: m.Int(42)"
    data = f"cbuiltins\nexec\n(S'{patch}'\n(dtR.".encode()
    assert _printed(f"Pickle.loads({data!r}).print()\n(1 + 1).print()", capsys) == (
        "None\n2\n"
    )


@pytest.mark.parametrize(
    ("data", "what"),
    [
        (
            b"cpoop.types.block\nBlock\n(cfunctools\npartial\n(cbuiltins\neval\n"
            b"S\"__import__('sys')\"\ntRtR.",
            "a block",
        ),
        (b"cbuiltins\n__import__\n(S'sys'\ntR.", "a module"),
        (b"cbuiltins\neval\n(S'lambda: 0'\ntR.", "a function"),
        (b"c_codecs\nencode\n.", "a builtin_function_or_method"),
    ],
)
def test_a_value_of_the_interpreter_s_own_is_refused(
    data: bytes, what: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("Pickle.UnpicklingError", f"Pickle.loads({data!r})", capsys) == (
        f"cannot load {what} — only POOP's values and the program's own "
        "classes are loaded\n"
    )


def test_a_program_class_the_data_changes_is_left_as_it_was(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = (
        b"cbuiltins\nsetattr\n(c__main__\nPoint\nS'sys'\n"
        b"cbuiltins\n__import__\n(S'sys'\ntRtR."
    )
    assert (
        _printed(
            _POINT + f"Pickle.loads({data!r}).print()\nPoint.has_attr('sys').print()",
            capsys,
        )
        == "None\nFalse\n"
    )


_STATED = """
class Box(object):
    def __setstate__(self, state):
        self.kind = state.class_().name()
"""


@pytest.mark.parametrize(
    "data",
    [
        b"c__main__\nBox\n)\x81I7\nb.",
        b"c__main__\nBox\n)\x81coperator\nadd\n(I3\nI4\ntRb.",
    ],
)
def test_a_program_class_is_handed_poop_values(
    data: bytes, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(_STATED + f"Pickle.loads({data!r}).kind.print()", capsys) == "int\n"


def test_a_program_class_never_sees_what_it_would_refuse(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = (
        b"\x80\x02c__main__\nBox\n)\x81cbuiltins\neval\n"
        b"X\x15\x00\x00\x00__import__('sys')    \x86b."
    )
    assert _caught(
        "Pickle.UnpicklingError", f"Pickle.loads({data!r})", capsys, _STATED
    ) == (
        "cannot load a builtin_function_or_method — only POOP's values and the "
        "program's own classes are loaded\n"
    )


@pytest.mark.parametrize(
    ("data", "total"),
    [
        (b"c__main__\nPoint\n(I1\nI2\ntR.", "3"),
        (b"c__main__\nPoint\n(coperator\nadd\n(I1\nI2\ntRI3\ntR.", "6"),
    ],
)
def test_a_class_the_data_calls_is_called_with_poop_values(
    data: bytes, total: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        _printed(_POINT + f"Pickle.loads({data!r}).sum().print()", capsys)
        == f"{total}\n"
    )


def test_instances_that_hold_each_other_load_once(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _POINT + "a = Point(1, 2)\nb = Point(a, 3)\na.x = b\n"
        "c = Pickle.loads(Pickle.dumps(b))\n"
        "c.x.x.is_identical(c).print()"
    )
    assert _printed(source, capsys) == "True\n"


@pytest.mark.parametrize(
    ("data", "sentence"),
    [
        (b"c__main__\nPoint\n)\x81I3\nb.", "it is an int, not a dict"),
        (b"c__main__\nPoint\n)\x81}I1\nI2\nsb.", "an attribute is named by an int"),
        (
            b"c__main__\nPoint\n)\x81(N(I1\nI2\ndtb.",
            "an attribute is named by an int",
        ),
    ],
)
def test_a_state_pickle_cannot_set_is_refused(
    data: bytes, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(
        "Pickle.UnpicklingError", f"Pickle.loads({data!r})", capsys, _POINT
    ) == (f"cannot load the state of a Point — {sentence}\n")


def test_a_state_of_attributes_and_slots_sets_both(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = b"c__main__\nPoint\n)\x81((dS'x'\nI1\ns(dS'y'\nI2\nstb."
    assert _printed(_POINT + f"Pickle.loads({data!r}).sum().print()", capsys) == "3\n"


@pytest.mark.parametrize(
    ("data", "sentence"),
    [
        (b"c__main__\nPoint\n(N(dS'x'\nI1\nstb.", "the class Point"),
        (b"cfractions\nFraction\n(N(dS'x'\nI1\nstb.", "the class Fraction"),
    ],
)
def test_data_cannot_change_a_class_or_a_stand_in(
    data: bytes, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(
        "Pickle.UnpicklingError", f"Pickle.loads({data!r})", capsys, _POINT
    ) == (f"cannot load data that changes {sentence}\n")


def test_a_fraction_whose_parts_the_data_changed_is_refused(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = b"cfractions\nFraction\n(S'1/2'\ntR(N(dS'_numerator'\nS'x'\nstb."
    assert _caught("Pickle.UnpicklingError", f"Pickle.loads({data!r})", capsys) == (
        "cannot load a Fraction — only POOP's values and the program's own "
        "classes are loaded\n"
    )


def test_a_fraction_loads_and_its_class_is_refused(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _printed(
        "Pickle.loads(Pickle.dumps(Fraction(1, 3))).print()\n"
        "Try(lambda: Pickle.loads(b'cfractions\\nFraction\\n.')).except_("
        "Pickle.UnpicklingError, lambda e: e.message().print()).run()",
        capsys,
    ) == (
        "1/3\ncannot load the class Fraction — only POOP's values and the "
        "program's own classes are loaded\n"
    )


@pytest.mark.parametrize(
    ("data", "kind", "sentence"),
    [
        (
            b"cjson\nloads\n(S'{'\ntR.",
            "Pickle.UnpicklingError",
            "reading the data raised JSONDecodeError: Expecting property name "
            "enclosed in double quotes: line 1 column 2 (char 1)",
        ),
        (
            b"c_codecs\nutf_8_decode\n(C\x01\xffN\x88tR.",
            "Pickle.UnpicklingError",
            "reading the data raised UnicodeDecodeError: 'utf-8' codec can't "
            "decode byte 0xff in position 0: invalid start byte",
        ),
        (b"cos\nstat\n(S'/no/such/path'\ntR.", "FileNotFoundError", None),
        (b"cpickle\nloads\n(C\x01xtR.", "Pickle.UnpicklingError", None),
        (
            b"cos\n_exit\n(I3\ntR.",
            "Pickle.UnpicklingError",
            "the process that read the data ended with code 3",
        ),
    ],
)
def test_a_failure_elsewhere_is_raised_here(
    data: bytes, kind: str, sentence: str | None, capsys: pytest.CaptureFixture[str]
) -> None:
    caught = _caught(kind, f"Pickle.loads({data!r})", capsys)
    assert caught if sentence is None else caught == f"{sentence}\n"


def test_data_that_exits_exits_the_program() -> None:
    data = b"csys\nexit\n(I3\ntR."
    with pytest.raises(SystemExit) as exc_info:
        Interpreter().run_source(f"Pickle.loads({data!r})")
    assert exc_info.value.code == 3


def test_an_unpickler_reads_on_after_data_read_elsewhere(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = b"cos\ngetcwd\n)R." + pickle.dumps([1, 2]) + b"coperator\nadd\n(I1\nI2\ntR."
    assert (
        _printed(
            f"f = Io.BytesIO({data!r})\nu = Pickle.Unpickler(f)\n"
            "(u.load() == Os.getcwd()).print()\nu.load().print()\n"
            "u.load().print()\n(f.tell() == f.getvalue().len()).print()",
            capsys,
        )
        == "True\n1 2\n3\nTrue\n"
    )


def test_an_unpickler_cannot_read_elsewhere_from_a_pipe(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "r, w = Os.pipe()\nOs.write(w, b'cos\\ngetcwd\\n)R.')\nOs.close(w)\n"
        "f = Os.fdopen(r, 'rb')\n"
        "Try(lambda: Pickle.Unpickler(f).load()).except_("
        "Pickle.UnpicklingError, lambda e: e.message().print()).run()\n"
        "f.close()"
    )
    assert _printed(source, capsys) == (
        "cannot load os.getcwd from a file that cannot seek back — data that "
        "names it is read again, in a process of its own\n"
    )


def test_getattr_of_any_other_class_is_read_elsewhere(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = b"cbuiltins\ngetattr\n(cdecimal\nDecimal\nS'from_float'\ntR(F0.5\ntR."
    assert _printed(f"Pickle.loads({data!r}).print()", capsys) == "0.5\n"


def _node_init(self: object, other: object) -> None:
    vars(self)["other"] = other


def _node_reduce(self: object, protocol: int) -> object:
    # Called with the instance it was made with, when it was made by a call.
    if "other" in vars(self):
        return (type(self), (vars(self)["other"],))
    return object.__reduce_ex__(self, protocol)


# A Python class a script's `__main__` holds, called with another instance.
_Node = type(
    "Node",
    (),
    {"__module__": "__main__", "__init__": _node_init, "__reduce_ex__": _node_reduce},
)


def test_an_instance_its_own_argument_s_state_holds_loads_once(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys.modules["__main__"], "Node", _Node, raising=False)
    inner = object.__new__(_Node)
    outer = _Node(inner)
    vars(inner)["back"] = outer
    data = pickle.dumps(outer, 2)
    program = (
        "class Node(object):\n    def __init__(self, other):\n"
        "        self.other = other\n"
    )
    assert (
        _printed(
            program
            + f"a = Pickle.loads({data!r})\na.other.back.is_identical(a).print()",
            capsys,
        )
        == "True\n"
    )


# What the process of its own answers is read with `records`; a global or a
# record no such process writes is refused there.


def test_an_answer_naming_a_foreign_global_is_refused() -> None:
    reader = pickle_._Unpickler(io.BytesIO(b"cos\nsystem\n."), records=True)
    with pytest.raises(UnpicklingError, match=r"cannot load os\.system"):
        reader.load()


def test_an_answer_with_a_record_no_process_writes_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(pickle_, "_program_class_named", lambda _name: _Node)
    reader = pickle_._Unpickler(
        io.BytesIO(b"c__main__\nNode\n)\x81I1\nb."), records=True
    )
    with pytest.raises(UnpicklingError, match="cannot load what the process"):
        reader.load()


def test_a_process_that_cannot_start_fails_as_python_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "executable", "/no/such/python")
    with pytest.raises(FileNotFoundError):
        pickle_.loaded(b"cos\ngetcwd\n)R.")


# --- the hooks a program's subclass overrides (ADR 241) ---

_ONLY = """
class Only(Pickle.Unpickler):
    def find_class(self, module, name):
        ("asked " + module + "." + name).print()
        found = super().find_class(module, name)
        return (name == "getcwd").or_(lambda: name == "Point").if_true_if_false(
            lambda: found,
            lambda: Pickle.UnpicklingError.raise_("forbidden " + module + "." + name),
        )
"""


def test_a_find_class_override_is_asked_and_lets_a_global_be_read(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _ONLY + (
        'Only(Io.BytesIO(b"cos\\ngetcwd\\n)R.")).load().is_instance(str).print()\n'
    )
    assert _printed(source, capsys) == "asked os.getcwd\nTrue\n"


def test_a_find_class_override_is_asked_about_every_global_before_any_runs(
    capfd: pytest.CaptureFixture[str],
) -> None:
    # The process that would run `os.system` writes to the descriptor itself.
    data = b"(cos\ngetcwd\n)Rcos\nsystem\n(S'echo ran'\ntR\x86."
    source = _ONLY + (
        f"Try(lambda: Only(Io.BytesIO({data!r})).load()).except_("
        "Pickle.UnpicklingError, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capfd) == (
        "asked os.getcwd\nasked os.system\nforbidden os.system\n"
    )


def test_a_find_class_override_is_asked_about_a_program_class(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _POINT
        + _ONLY
        + "Only(Io.BytesIO(Pickle.dumps(Point(1, 2)))).load().sum().print()\n"
    )
    assert _printed(source, capsys) == "asked __main__.Point\n3\n"


def test_a_find_class_override_reads_a_native_here(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Any(Pickle.Unpickler):\n"
        "    def find_class(self, module, name):\n"
        "        return super().find_class(module, name)\n"
        "Any(Io.BytesIO(Pickle.dumps(Decimal('1.5'), 2))).load().print()\n"
    )
    assert _printed(source, capsys) == "1.5\n"


_ANY = """
class Any(Pickle.Unpickler):
    def find_class(self, module, name):
        ("asked " + module + "." + name).print()
        return super().find_class(module, name)
"""


@pytest.mark.parametrize(
    ("value", "found", "what"),
    [
        # A call, then items set on what it answered.
        (collections.OrderedDict(a=1), "collections.OrderedDict", "an OrderedDict"),
        # A call, then items appended through its `extend`.
        (collections.deque([1, 2]), "collections.deque", "a deque"),
        # An instance made bare, then handed its state.
        (argparse.Namespace(a=1), "argparse.Namespace", "a Namespace"),
    ],
    ids=["items", "appended", "state"],
)
def test_a_find_class_override_is_asked_about_a_whole_foreign_value(
    value: object, found: str, what: str, capsys: pytest.CaptureFixture[str]
) -> None:
    send = f"Any(Io.BytesIO({pickle.dumps(value, 2)!r})).load()"
    assert _caught("Pickle.UnpicklingError", send, capsys, _ANY) == (
        f"asked {found}\ncannot load {what} — only POOP's values and the "
        "program's own classes are loaded\n"
    )


def test_a_program_class_named_twice_comes_back_as_itself_twice(
    capsys: pytest.CaptureFixture[str],
) -> None:
    data = b"(c__main__\nPoint\nc__main__\nPoint\nt."
    source = _POINT + (
        f"t = Pickle.loads({data!r})\n"
        "(t.at(0) == Point).print()\n"
        "t.at(1).is_identical(t.at(0)).print()\n"
    )
    assert _printed(source, capsys) == "True\nTrue\n"


def test_a_find_class_override_is_asked_about_a_program_class_by_reference(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The process that reads a foreign global writes a program class back as
    # the reference `class:Point`; read here, it goes to `find_class` as the
    # global `__main__.Point`.
    source = (
        _POINT
        + _ONLY
        + '(Only(Io.BytesIO(b"Pclass:Point\\n.")).load() == Point).print()\n'
    )
    assert _printed(source, capsys) == "asked __main__.Point\nTrue\n"


def test_find_class_answers_a_global_or_a_program_class(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _POINT + (
        "u = Pickle.Unpickler(Io.BytesIO())\n"
        'u.find_class("os", "getcwd").print()\n'
        '(u.find_class("__main__", "Point") == Point).print()\n'
    )
    assert _printed(source, capsys) == "<global os.getcwd>\nTrue\n"


@pytest.mark.parametrize(
    ("send", "message"),
    [
        (
            'Odd(Io.BytesIO(b"cos\\ngetcwd\\n)R.")).load()',
            "#find_class must answer what the mirror's own #find_class answers "
            "or one of the program's classes, got an int",
        ),
        (
            'Pickle.Unpickler(Io.BytesIO()).find_class(1, "x")',
            "#find_class's module must be a str, got an int",
        ),
        (
            "Pickle.Unpickler(Io.BytesIO()).find_class('os', 1).kind()",
            "#find_class's name must be a str, got an int",
        ),
    ],
)
def test_find_class_refuses_a_wrong_kind(send: str, message: str) -> None:
    program = (
        "class Odd(Pickle.Unpickler):\n"
        "    def find_class(self, module, name):\n"
        "        return 5\n"
    )
    assert message in _refusal(program + send + "\n")


def test_persistent_id_and_persistent_load_reach_the_program_s_overrides(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _POINT + (
        "class Ids(Pickle.Pickler):\n"
        "    def persistent_id(self, obj):\n"
        "        return obj.is_instance(Point).if_true_if_false(\n"
        '            lambda: ("point", obj.x), lambda: None)\n'
        "class Loads(Pickle.Unpickler):\n"
        "    def persistent_load(self, pid):\n"
        '        ("loading " + pid.at(0)).print()\n'
        "        return Point(pid.at(1) * 10, 0)\n"
        "f = Io.BytesIO()\n"
        "Ids(f).dump([Point(1, 2), 2])\n"
        "f.seek(0)\n"
        "xs = Loads(f).load()\n"
        "xs.at(0).x.print()\n"
        "xs.at(1).print()\n"
    )
    assert _printed(source, capsys) == "loading point\n10\n2\n"


def test_the_mirror_s_own_persistent_hooks_are_python_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "Pickle.Pickler(Io.BytesIO()).persistent_id(1).print()\n"
        "Try(lambda: Pickle.Unpickler(Io.BytesIO()).persistent_load(1)).except_("
        "Pickle.UnpicklingError, lambda e: e.message().print()).run()\n"
    )
    assert _printed(source, capsys) == (
        "None\nA load persistent id instruction was encountered, but no "
        "persistent_load function was specified.\n"
    )


@pytest.mark.parametrize("hook", ["reducer_override", "dispatch_table"])
def test_a_pickler_hook_with_no_poop_form_is_refused(hook: str) -> None:
    source = (
        "class Reducing(Pickle.Pickler):\n"
        f"    def {hook}(self, obj):\n"
        "        return None\n"
        "Reducing(Io.BytesIO())\n"
    )
    assert f"Reducing defines {hook}, which has no POOP form" in _refusal(source)


def test_a_global_has_no_maker() -> None:
    assert "a global is answered by an Unpickler's #find_class" in _refusal(
        "Pickle.Unpickler(Io.BytesIO()).find_class('os', 'getcwd').class_()()\n"
    )


# --- an enum's members and a named tuple, written by their class (ADR 242) ---

_KINDS = """
class Color(Enum):
    RED = 1
    BLUE = 2
class Shade(IntEnum):
    DARK = 7
P = namedtuple("P", ["x", "y"])
"""


def test_an_enum_member_comes_back_as_the_member(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _KINDS + (
        "back = Pickle.loads(Pickle.dumps([Color.RED, Color.BLUE, Shade.DARK]))\n"
        "back.at(0).is_identical(Color.RED).print()\n"
        "back.at(1).name.print()\n"
        "back.at(2).is_identical(Shade.DARK).print()\n"
        "Pickle.loads(Pickle.dumps(Color)).print()\n"
    )
    assert _printed(source, capsys) == "True\nBLUE\nTrue\nColor\n"


def test_a_named_tuple_comes_back_as_its_class(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _KINDS + (
        "back = Pickle.loads(Pickle.dumps(P(1, [2])))\n"
        "[back].print()\n"
        "back.is_instance(P).print()\n"
        "back.y.len().print()\n"
        "Pickle.loads(Pickle.dumps(P)).print()\n"
    )
    assert _printed(source, capsys) == "P(x=1, y=[2])\nTrue\n1\nP\n"


def test_python_s_named_tuple_and_enum_member_load_as_the_program_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # What CPython writes for `__main__.P(1, 2)`, by `NEWOBJ`, and for
    # `__main__.Color.BLUE`, by calling the class with the value.
    tuple_data = b"\x80\x02c__main__\nP\nK\x01K\x02\x86\x81."
    member_data = b"\x80\x02c__main__\nColor\nK\x02\x85R."
    source = _KINDS + (
        f"[Pickle.loads({tuple_data!r})].print()\n"
        f"Pickle.loads({member_data!r}).is_identical(Color.BLUE).print()\n"
    )
    assert _printed(source, capsys) == "P(x=1, y=2)\nTrue\n"


def test_a_named_tuple_not_at_the_top_level_is_refused() -> None:
    source = 'make = lambda: namedtuple("Inner", ["a"])\nPickle.dumps(make()(1))\n'
    assert "only a class the program defines at its top level is found again" in (
        _refusal(source)
    )


def test_an_array_pickles_as_python_s_and_comes_back_a_copy(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        'a = Array("d", [1.5, 2.5])\n'
        "b = Pickle.loads(Pickle.dumps(a))\n"
        "b.print()\nb.class_().name().print()\nb.is_identical(a).print()\n"
        "both = Pickle.loads(Pickle.dumps([a, a], protocol=2))\n"
        "both.at(0).is_identical(both.at(1)).print()\n"
        'Pickle.loads(Pickle.dumps(Array("w", "hi"), protocol=0)).print()\n',
        capsys,
    )
    assert printed == "array('d', [1.5, 2.5])\narray\nFalse\nTrue\narray('w', 'hi')\n"


@pytest.mark.parametrize("protocol", [0, 2, 5])
def test_python_s_pickled_array_loads_as_poop_s(
    protocol: int, capsys: pytest.CaptureFixture[str]
) -> None:
    import array  # noqa: PLC0415 — only here

    data = pickle.dumps(array.array("i", [4, 5]), protocol=protocol)
    printed = _printed(f"Pickle.loads({data!r}).print()\n", capsys)
    assert printed == "array('i', [4, 5])\n"
    again = pickle_.dumped(pickle_.loaded(data))
    assert pickle.loads(again) == array.array("i", [4, 5])  # noqa: S301 — our own bytes


def test_a_member_whose_value_is_a_tuple_is_pickled(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source("""
TT = namedtuple("TT", "id size")
class Planet(Enum):
    EARTH = 5.97, 6.37
    MARS = TT(0, 3)
[Planet.EARTH, Planet.MARS].do(
    lambda p: Pickle.loads(Pickle.dumps(p)).is_identical(p).print()
)
""")
    assert capsys.readouterr().out == "True\nTrue\n"


def test_what_a_mirror_answers_is_pickled_as_a_plain_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
letter = Email.message.EmailMessage()
letter.at_put("To", "ana@example.com")
Pickle.loads(Pickle.dumps(letter.at("To"))).print()
replies = Http.client.responses
(Pickle.loads(Pickle.dumps(replies)) == replies).print()
"""
    assert _printed(source, capsys) == "ana@example.com\nTrue\n"
