import difflib
from typing import TYPE_CHECKING

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types.difflib_ import Difflib

if TYPE_CHECKING:
    from collections.abc import Callable


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def _caught(kind: str, send: str, capsys: pytest.CaptureFixture[str]) -> str:
    return _printed(
        f"Try(lambda: {send}).except_({kind}, lambda e: e.message().print()).run()",
        capsys,
    )


def test_difflib_mirrors_every_name_of_the_difflib_module() -> None:
    mirrored = {name for name in vars(Difflib) if not name.startswith("_")}
    assert mirrored == set(difflib.__all__)


@pytest.mark.parametrize("name", ["SequenceMatcher", "Differ", "HtmlDiff"])
def test_a_difflib_class_answers_every_method_of_python_s(name: str) -> None:
    native = getattr(difflib, name)
    public = {n for n in vars(native) if not n.startswith("_")}
    assert public <= set(vars(getattr(Difflib, name)))


def test_difflib_is_named_difflib(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Difflib.name().print()", capsys) == "Difflib\n"


def test_difflib_has_no_instances() -> None:
    assert (
        "TypeError: Difflib has no instances — send its functions to the class, "
        'as in Difflib.get_close_matches("appel", ["apple", "ape"])'
    ) in _refusal("Difflib()")


def test_difflib_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Difflib = 1")


_A = ["one\n", "two\n", "three\n"]
_B = ["one\n", "too\n", "three\n", "four\n"]


@pytest.mark.parametrize(
    ("send", "native"),
    [
        (
            'Difflib.get_close_matches("appel", ["ape", "apple", "peach", "puppy"])',
            difflib.get_close_matches("appel", ["ape", "apple", "peach", "puppy"]),
        ),
        (
            'Difflib.get_close_matches("appel", ("ape", "apple"), 1, 0.2)',
            difflib.get_close_matches("appel", ("ape", "apple"), 1, 0.2),
        ),
        (f"list(Difflib.ndiff({_A!r}, {_B!r}))", list(difflib.ndiff(_A, _B))),
        (
            f"list(Difflib.ndiff({_A!r}, {_B!r}, None, None))",
            list(difflib.ndiff(_A, _B, None, None)),
        ),
        (
            f"list(Difflib.ndiff({_A!r}, {_B!r}, lambda line: line.startswith('f')))",
            list(difflib.ndiff(_A, _B, lambda line: line.startswith("f"))),
        ),
        (
            f"list(Difflib.unified_diff({_A!r}, {_B!r}, 'a.txt', 'b.txt'))",
            list(difflib.unified_diff(_A, _B, "a.txt", "b.txt")),
        ),
        (
            f"list(Difflib.unified_diff({_A!r}, {_B!r}, n=0, lineterm=''))",
            list(difflib.unified_diff(_A, _B, n=0, lineterm="")),
        ),
        (
            f"list(Difflib.unified_diff({_A!r}, {_B!r}, color=True))",
            list(difflib.unified_diff(_A, _B, color=True)),
        ),
        (
            f"list(Difflib.context_diff({_A!r}, {_B!r}, 'a', 'b', 'then', 'now', 1))",
            list(difflib.context_diff(_A, _B, "a", "b", "then", "now", 1)),
        ),
        (
            f"list(Difflib.restore(list(Difflib.ndiff({_A!r}, {_B!r})), 2))",
            _B,
        ),
        (
            f"list(Difflib.Differ().compare({_A!r}, {_B!r}))",
            list(difflib.Differ().compare(_A, _B)),
        ),
        (
            f"list(Difflib.Differ(charjunk=lambda c: c == 'o').compare({_A!r}, {_B!r}))",
            list(difflib.Differ(charjunk=lambda c: c == "o").compare(_A, _B)),
        ),
        ("Difflib.IS_CHARACTER_JUNK(' ')", True),
        ("Difflib.IS_CHARACTER_JUNK('x', 'x')", True),
        ("Difflib.IS_LINE_JUNK(' # \\n')", True),
        ("Difflib.IS_LINE_JUNK('ab', Re.compile('a'))", True),
        ("Difflib.IS_LINE_JUNK('b')", False),
    ],
)
def test_a_function_answers_what_difflib_answers(
    send: str, native: object, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"({send} == {native!r}).print()", capsys) == "True\n"


def test_diff_bytes_takes_difflib_s_own_function(
    capsys: pytest.CaptureFixture[str],
) -> None:
    a, b = [b"one\n", b"two\n"], [b"one\n", b"too\n"]
    for name in ("unified_diff", "context_diff"):
        native = list(difflib.diff_bytes(getattr(difflib, name), a, b, b"x", b"y", n=1))
        send = (
            f"list(Difflib.diff_bytes(Difflib.{name}, {a!r}, {b!r}, b'x', b'y', n=1))"
        )
        assert _printed(f"({send} == {native!r}).print()", capsys) == "True\n"


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Difflib.ndiff(['a'], ['b'])", "<ndiff>"),
        ("Difflib.unified_diff(['a'], ['b'])", "<unified_diff>"),
        ("sm.ratio()", "0.75"),
        ("sm.quick_ratio()", "0.75"),
        ("sm.real_quick_ratio()", "1.0"),
        ("sm.find_longest_match().repr()", "Match(a=1, b=0, size=3)"),
        ("sm.find_longest_match(0, 2, 0, 4).repr()", "Match(a=1, b=0, size=1)"),
        ("sm.find_longest_match().class_name()", "Match"),
        ("sm.get_matching_blocks().at(1).repr()", "Match(a=4, b=4, size=0)"),
        (
            "sm.get_opcodes().repr()",
            "[('delete', 0, 1, 0, 0), ('equal', 1, 4, 0, 3), ('insert', 4, 4, 3, 4)]",
        ),
        ("list(sm.get_grouped_opcodes(0)).len()", "2"),
        ("sm.get_grouped_opcodes()", "<get_grouped_opcodes>"),
        ("sm.a", "abcd"),
        ("sm.b", "bcde"),
        ("sm.isjunk", "None"),
        ("sm.autojunk", "True"),
        ("sm.b2j.repr()", "{'b': [0], 'c': [1], 'd': [2], 'e': [3]}"),
        ("sm.bjunk.len()", "0"),
        ("sm.bpopular.len()", "0"),
        ("sm.fullbcount", "None"),
        ("sm.matching_blocks", "None"),
        ("sm.opcodes", "None"),
    ],
)
def test_a_sequence_matcher_answers_what_python_s_answers(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f'sm = Difflib.SequenceMatcher(None, "abcd", "bcde")\n({send}).print()'
    assert _printed(source, capsys) == f"{printed}\n"


def test_a_sequence_matcher_keeps_what_it_computed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'sm = Difflib.SequenceMatcher(None, "abcd", "bcde")\n'
        "sm.get_opcodes()\n"
        "sm.quick_ratio()\n"
        "sm.matching_blocks.len().print()\n"
        "sm.opcodes.len().print()\n"
        "sm.fullbcount.len().print()"
    )
    assert _printed(source, capsys) == "2\n3\n4\n"


def test_a_sequence_matcher_compares_lists_of_values(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "sm = Difflib.SequenceMatcher(lambda x: x == 0, [1, 2, 3], [0, 2, 3, 4])\n"
        "sm.ratio().print()\n"
        "sm.bjunk.print()\n"
        "sm.isjunk(0).print()\n"
        "sm.set_seqs((5, 2), [2, 0])\n"
        "sm.a.print()\n"
        "sm.get_matching_blocks().at(0).print()\n"
        'sm.set_seq1("ab")\n'
        'sm.set_seq2("xb")\n'
        "sm.b.print()\n"
        "sm.ratio().print()"
    )
    assert (
        _printed(source, capsys)
        == "0.5714285714285714\n{0}\nTrue\n5 2\n1 0 1\nxb\n0.5\n"
    )


def test_a_junk_filter_reads_characters_of_a_str(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'sm = Difflib.SequenceMatcher(lambda c: c == " ", "a b", "a  c", False)\n'
        "sm.bjunk.print()\n"
        "sm.autojunk.print()"
    )
    assert _printed(source, capsys) == "{' '}\nFalse\n"


def test_a_match_is_a_named_tuple(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "m = Difflib.Match(1, 2, 3)\n"
        "(m.a, m.b, m.size).print()\n"
        "i, j, k = m\n"
        "(i + j + k).print()\n"
        "m.at(2).print()\n"
        "(m == (1, 2, 3)).print()"
    )
    assert _printed(source, capsys) == "1 2 3\n6\n3\nTrue\n"


def test_a_differ_s_filters_are_attributes(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "d = Difflib.Differ()\n"
        "d.linejunk.print()\n"
        "d.charjunk = lambda c: c == 'o'\n"
        "list(d.compare(['two\\n'], ['too\\n'])).len().print()\n"
        "d.charjunk = None\n"
        "d.charjunk.print()"
    )
    assert _printed(source, capsys) == "None\n4\nNone\n"


@pytest.mark.parametrize(
    ("send", "native"),
    [
        ("h.make_table(a, b)", lambda: difflib.HtmlDiff().make_table(_A, _B)),
        (
            "h.make_table(a, b, 'old', 'new', True, 1)",
            lambda: difflib.HtmlDiff().make_table(_A, _B, "old", "new", True, 1),
        ),
        (
            "h.make_file(a, b, charset='ascii')",
            lambda: difflib.HtmlDiff().make_file(_A, _B, charset="ascii"),
        ),
        (
            "Difflib.HtmlDiff(4, 20, None, None).make_table(a, b)",
            lambda: difflib.HtmlDiff(4, 20, None, None).make_table(_A, _B),
        ),
        (
            "Difflib.HtmlDiff(linejunk=lambda line: line == 'x').make_table(a, b)",
            lambda: difflib.HtmlDiff(linejunk=lambda line: line == "x").make_table(
                _A, _B
            ),
        ),
    ],
)
def test_an_html_diff_lays_out_as_python_s(
    send: str,
    native: Callable[[], str],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # `HtmlDiff` numbers its anchors from a class-wide counter, so each side
    # starts it from 0.
    monkeypatch.setattr(difflib.HtmlDiff, "_default_prefix", 0)
    source = f"a = {_A!r}\nb = {_B!r}\nh = Difflib.HtmlDiff()\n({send}).print()"
    printed = _printed(source, capsys)
    monkeypatch.setattr(difflib.HtmlDiff, "_default_prefix", 0)
    assert printed == f"{native()}\n"


@pytest.mark.parametrize(
    ("kind", "send", "sentence"),
    [
        ("ValueError", 'Difflib.get_close_matches("a", ["a"], 0)', "n must be > 0: 0"),
        (
            "ValueError",
            'Difflib.get_close_matches("a", ["a"], 1, 2)',
            "cutoff must be in [0.0, 1.0]: 2",
        ),
        (
            "ValueError",
            "Difflib.restore(['  a'], 3)",
            "unknown delta choice (must be 1 or 2): 3",
        ),
    ],
)
def test_a_wrong_value_raises_difflib_s_exception(
    kind: str, send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught(kind, send, capsys) == f"{sentence}\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("Difflib.ndiff('a', ['b'])", "#ndiff expects a as a list of strs, got a str"),
        ("Difflib.ndiff([1], ['b'])", "#ndiff expects a as a list of strs, got an int"),
        (
            "Difflib.diff_bytes(Difflib.unified_diff, 'a', [])",
            "#diff_bytes expects a as a list of bytes, got a str",
        ),
        (
            "Difflib.diff_bytes('x', [], [])",
            "#diff_bytes's dfunc must be Difflib.unified_diff or Difflib.context_diff, got a str",
        ),
        (
            "Difflib.SequenceMatcher(None, 5)",
            "#SequenceMatcher expects a str, a list or a tuple, got an int",
        ),
        (
            "Difflib.get_close_matches('a', 'abc')",
            "#get_close_matches expects a list, got a str",
        ),
        (
            "Difflib.SequenceMatcher(5)",
            "#SequenceMatcher expects a block, got an int — write .SequenceMatcher(lambda x: …)",
        ),
        (
            "Difflib.IS_LINE_JUNK('a', 'a')",
            "#IS_LINE_JUNK's pat must be a compiled str Pattern, got a str",
        ),
        (
            "Difflib.IS_LINE_JUNK('a', Re.compile(b'a'))",
            "#IS_LINE_JUNK's pat must be a compiled str Pattern, got a Pattern",
        ),
        (
            "Difflib.Differ(linejunk=5)",
            "#linejunk expects a block, got an int — write .linejunk(lambda line: …)",
        ),
        (
            "Difflib.Differ(charjunk=5)",
            "#charjunk expects a block, got an int — write .charjunk(lambda ch: …)",
        ),
        (
            "Difflib.unified_diff([], [], fromfile=1)",
            "#unified_diff expects fromfile as a str, got an int",
        ),
    ],
)
def test_a_wrong_kind_is_refused_in_poop_s_words(
    send: str, sentence: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _caught("TypeError", send, capsys) == f"{sentence}\n"
