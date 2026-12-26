"""`Multiprocessing.Value`, `Array`, `RawValue` and `RawArray`: shared C values (ADR 251)."""

import multiprocessing
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture(autouse=True)
def _start_method() -> Iterator[None]:
    """Each test leaves the start method as it found it."""
    saved = multiprocessing.get_start_method(allow_none=True)
    yield
    multiprocessing.set_start_method(saved, force=True)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_children_write_what_the_parent_reads(
    capsys: pytest.CaptureFixture[str],
) -> None:
    printed = _printed(
        'v = Multiprocessing.Value("i", 0)\n'
        'a = Multiprocessing.Array("d", [0.5, 1.5, 2.5])\n'
        'r = Multiprocessing.RawArray("i", 3)\n'
        "class W:\n"
        "    def work(self, n):\n"
        "        With(lambda: v.get_lock()).do(lambda _: self.bump())\n"
        "        a.at_put(n, a.at(n) * 2)\n"
        "        r.at_put(n, n + 10)\n"
        "    def bump(self):\n"
        "        v.value = v.value + 1\n"
        "ps = list(range(3).map(lambda n: Multiprocessing.Process(target=W().work, args=(n,))))\n"
        "ps.do(lambda p: p.start())\nps.do(lambda p: p.join())\n"
        "v.value.print()\nv.print()\nv.class_().name().print()\n"
        "list(a).print()\na.len().print()\na.print()\na.class_().name().print()\n"
        "list(r).print()\nr.class_().name().print()\nr.print()\nr.len().print()\n",
        capsys,
    )
    assert printed == (
        "3\n<Synchronized wrapper for c_int(3)>\nSynchronized\n"
        "1.0 3.0 5.0\n3\n"
        "<SynchronizedArray wrapper for <multiprocessing.sharedctypes.c_double_Array_3 object>>\n"
        "SynchronizedArray\n"
        "10 11 12\nc_int_Array_3\n<multiprocessing.sharedctypes.c_int_Array_3 object>\n3\n"
    )


def test_text_arrays_answer_value_and_raw(capsys: pytest.CaptureFixture[str]) -> None:
    printed = _printed(
        's = Multiprocessing.Array("c", b"hey")\n'
        "s.value.print()\ns.raw.print()\n"
        's.value = b"yo"\ns.raw.print()\ns.class_().name().print()\n'
        "s.get_obj().class_().name().print()\n"
        'u = Multiprocessing.RawArray("u", "hé")\nu.value.print()\n'
        'u.value = "a"\nu.value.print()\nu.class_().name().print()\n'
        'Multiprocessing.RawArray("c", 3).raw.print()\n'
        'Multiprocessing.Array("c", 2, lock=False).value.print()\n',
        capsys,
    )
    assert printed == (
        "b'hey'\nb'hey'\nb'yo\\x00'\nSynchronizedString\nc_char_Array_3\n"
        "hé\na\nc_wchar_Array_2\nb'\\x00\\x00\\x00'\nb''\n"
    )


def test_raw_values_locks_and_contexts(capsys: pytest.CaptureFixture[str]) -> None:
    printed = _printed(
        'r = Multiprocessing.RawValue("d", 2.5)\nr.print()\nr.class_().name().print()\n'
        "r.value = 4\nr.value.print()\n"
        'Multiprocessing.Value("i", 1, lock=False).class_().name().print()\n'
        "lock = Multiprocessing.RLock()\n"
        'v = Multiprocessing.Value("b", 7, lock=lock)\n'
        "v.get_lock().class_().name().print()\n"
        "v.acquire().print()\nv.release()\n"
        "With(lambda: v).do(lambda held: held.print())\n"
        "v.get_obj().print()\n"
        'Multiprocessing.Value("i", 1, lock=Multiprocessing.Lock()).get_lock().print()\n'
        'Multiprocessing.get_context("fork").Value("i", 4).value.print()\n'
        'Multiprocessing.get_context("fork").Array("i", [1, 2]).len().print()\n'
        'Multiprocessing.get_context("fork").RawValue("h", 3).value.print()\n'
        'list(Multiprocessing.get_context("fork").RawArray("B", b"ab")).print()\n'
        'Multiprocessing.Value("i").value.print()\n',
        capsys,
    )
    assert printed.split("\n")[:9] == [
        "c_double(2.5)",
        "c_double",
        "4.0",
        "c_int",
        "RLock",
        "True",
        "True",
        "c_byte(7)",
        printed.split("\n")[8],
    ]
    assert printed.split("\n")[8].startswith("<Lock(owner=")
    assert printed.split("\n")[9:] == ["4", "2", "3", "97 98", "0", ""]


def test_the_refusals_are_pythons_in_poop_s_words() -> None:
    assert (
        "bad typecode (must be one of c, b, B, u, h, H, i, I, l, L, q, Q, f or d)"
        in (_refusal('Multiprocessing.Value("zz", 0)'))
    )
    assert "#Value's typecode must be a str, got an int" in _refusal(
        "Multiprocessing.Value(5, 0)"
    )
    assert "c_double_Array_3 has no element at 7 — it has 3 elements" in _refusal(
        'Multiprocessing.Array("d", 3).at(7)'
    )
    assert "a c_double holds a float, got a str" in _refusal(
        'Multiprocessing.Array("d", 3).at_put(-1, "x")'
    )
    assert "a c_int holds an int, got a str" in _refusal(
        'v = Multiprocessing.Value("i", 0)\nv.value = "x"'
    )
    assert "a c_char_Array_2 holds a bytes, got an int" in _refusal(
        'Multiprocessing.RawArray("c", 2).value = 5'
    )
    assert "a c_wchar holds a str of length 1, got an int" in _refusal(
        'Multiprocessing.RawArray("u", 2).at_put(0, 5)'
    )
    assert "SynchronizedArray does not understand #value" in _refusal(
        'Multiprocessing.Array("d", 3).value'
    )
    assert "#Array's lock must be a bool or a lock, got an int" in _refusal(
        'Multiprocessing.Array("d", 3, lock=1)'
    )
    assert "#Array's size_or_initializer must be an int or a sequence, got a float" in (
        _refusal('Multiprocessing.Array("d", 1.5)')
    )
    assert "#RawValue: " in _refusal('Multiprocessing.RawValue("i", 1, 2)')
    assert "Synchronized has no constructor" in _refusal(
        'Multiprocessing.Value("i").class_()()'
    )
    assert "c_int has no constructor" in _refusal(
        'Multiprocessing.RawValue("i").class_()()'
    )
    assert "c_int_Array_1 has no constructor" in _refusal(
        'Multiprocessing.RawArray("i", 1).class_()()'
    )
    assert "AssertionError" in _refusal('Multiprocessing.Value("i").release()')


def test_python_s_len_and_a_write_in_the_parent() -> None:
    from poop.types.int import Int  # noqa: PLC0415 — only here
    from poop.types.multiprocessing_shared import array, raw_array  # noqa: PLC0415 — only here
    from poop.types.string import Str  # noqa: PLC0415 — only here

    raw = raw_array(Str("i"), Int(2))
    raw.at_put(Int(1), Int(5))
    assert len(raw) == 2  # ty: ignore[invalid-argument-type]
    assert raw.at(Int(-1)) == Int(5)
    assert len(array(Str("i"), Int(4), True)) == 4  # ty: ignore[invalid-argument-type]


def test_a_shared_array_answers_a_slice(capsys: pytest.CaptureFixture[str]) -> None:
    Interpreter().run_source(
        'Multiprocessing.Array("i", [1, 2, 3]).slice(1).repr().print()\n'
        'Multiprocessing.RawArray("i", [1, 2, 3]).slice(0, 3, 2).repr().print()\n'
        'Multiprocessing.Array("c", b"abc").slice(0, 2).print()\n'
    )
    assert capsys.readouterr().out == "[2, 3]\n[1, 3]\nb'ab'\n"
