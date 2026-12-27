import itertools

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.boolean import true
from poop.types.int import Int
from poop.types.itertools_ import Itertools
from poop.types.list import List
lazy from poop.types.object import Object


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_itertools_mirrors_every_public_name_of_the_itertools_module() -> None:
    # A later Python's new name fails here rather than going unmirrored.
    mirrored = {name for name in vars(Itertools) if is_message(name)}
    assert mirrored == {name for name in dir(itertools) if not name.startswith("_")}


def test_itertools_is_named_itertools(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Itertools.name().print()", capsys) == "Itertools\n"


def test_itertools_has_no_instances() -> None:
    assert (
        "TypeError: Itertools has no instances — send its functions to the "
        "class, as in Itertools.count(1)"
    ) in _refusal("Itertools()")


def test_itertools_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Itertools = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("list(Itertools.chain([1, 2], (3,))).print()", "1 2 3"),
        ("list(Itertools.chain()).repr().print()", "[]"),
        ("list(Itertools.chain.from_iterable([[1], [2, 3]])).print()", "1 2 3"),
        (
            'list(Itertools.product("ab", repeat=2)).repr().print()',
            "[('a', 'a'), ('a', 'b'), ('b', 'a'), ('b', 'b')]",
        ),
        (
            "list(Itertools.product([1, 2], (3,))).repr().print()",
            "[(1, 3), (2, 3)]",
        ),
        ("list(Itertools.pairwise([1, 2, 3])).repr().print()", "[(1, 2), (2, 3)]"),
        ("list(Itertools.accumulate([1, 2, 3])).print()", "1 3 6"),
        (
            "list(Itertools.accumulate([1, 2, 3], lambda a, b: a * b)).print()",
            "1 2 6",
        ),
        ("list(Itertools.accumulate([1, 2], initial=10)).print()", "10 11 13"),
        (
            'list(Itertools.batched("abcde", 2)).repr().print()',
            "[('a', 'b'), ('c', 'd'), ('e',)]",
        ),
        (
            'list(Itertools.combinations("abc", 2)).repr().print()',
            "[('a', 'b'), ('a', 'c'), ('b', 'c')]",
        ),
        (
            'list(Itertools.combinations_with_replacement("ab", 2)).repr().print()',
            "[('a', 'a'), ('a', 'b'), ('b', 'b')]",
        ),
        ('list(Itertools.permutations("abc")).len().print()', "6"),
        ('list(Itertools.permutations("abc", 2)).len().print()', "6"),
        (
            'list(Itertools.compress("abcd", [True, False, 1, 0])).print()',
            "a c",
        ),
        ("list(Itertools.takewhile(lambda x: x < 3, [1, 2, 3, 1])).print()", "1 2"),
        ("list(Itertools.dropwhile(lambda x: x < 3, [1, 2, 3, 1])).print()", "3 1"),
        (
            "list(Itertools.filterfalse(lambda x: x % 2 == 0, range(6))).print()",
            "1 3 5",
        ),
        (
            'list(Itertools.filterfalse(None, [0, 1, "", "a"])).repr().print()',
            "[0, '']",
        ),
        (
            "list(Itertools.starmap(lambda a, b: a ** b, [(2, 3), (3, 2)])).print()",
            "8 9",
        ),
        (
            'list(Itertools.zip_longest("ab", "x", fillvalue="-")).repr().print()',
            "[('a', 'x'), ('b', '-')]",
        ),
        (
            'list(Itertools.zip_longest("ab", "x")).repr().print()',
            "[('a', 'x'), ('b', None)]",
        ),
        ('list(Itertools.repeat("x", 3)).print()', "x x x"),
        ('list(Itertools.islice(Itertools.cycle("ab"), 5)).print()', "a b a b a"),
        ("list(Itertools.islice(range(10), 2, 8, 2)).print()", "2 4 6"),
        ("list(Itertools.islice(range(4), 2, None)).print()", "2 3"),
        ("Itertools.count().class_name().print()", "count"),
        ("Itertools.count().print()", "count(0)"),
        ("Itertools.cycle([1]).print()", "<cycle>"),
        ("Itertools.repeat(1).print()", "repeat(1)"),
        ("Itertools.count(0.5, 0.25).next().repr().print()", "0.5"),
        ("Itertools.count(3).next().class_name().print()", "int"),
        ("Itertools.repeat(1).map(lambda x: x + 1).next().print()", "2"),
        ("Itertools.chain.name().print()", "chain"),
    ],
)
def test_itertools_answers_python_s_values(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(send, capsys) == printed + "\n"


def test_count_is_walked_only_as_far_as_asked(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "c = Itertools.count(10, 5)\nc.next().print()\nc.next().print()"
    assert _printed(source, capsys) == "10\n15\n"


def test_groupby_answers_runs_with_their_key(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        'Itertools.groupby(["ab", "ac", "b"], key=lambda w: w.at(0))'
        ".do(lambda k, g: (k, list(g)).print())"
    )
    assert _printed(source, capsys) == "a ['ab', 'ac']\nb ['b']\n"


def test_groupby_without_a_key_groups_equal_elements(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'Itertools.groupby("aab").do(lambda k, g: g.class_name().print())'
    assert _printed(source, capsys) == "grouper\ngrouper\n"


def test_tee_answers_independent_iterators(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "a, b = Itertools.tee([1, 2], 2)\n"
        "list(a).print()\nlist(b).print()\na.class_name().print()"
    )
    assert _printed(source, capsys) == "1 2\n1 2\ntee\n"


def test_an_iterator_answers_has_next(capsys: pytest.CaptureFixture[str]) -> None:
    source = "p = Itertools.pairwise([1])\np.has_next().print()"
    assert _printed(source, capsys) == "False\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        ("Itertools.cycle(5)", "TypeError: #cycle expects a collection, got an int"),
        (
            "Itertools.chain([1], 2)",
            "TypeError: #chain expects a collection, got an int",
        ),
        (
            "list(Itertools.chain.from_iterable([1]))",
            "TypeError: #from_iterable expects a collection, got an int",
        ),
        (
            "Itertools.takewhile(5, [1])",
            "TypeError: #takewhile expects a block, got an int — "
            "write .takewhile(lambda item: …)",
        ),
        (
            "Itertools.accumulate([1], 5)",
            "TypeError: #accumulate expects a block, got an int — "
            "write .accumulate(lambda a, b: …)",
        ),
        (
            "Itertools.groupby([1], key=5)",
            "TypeError: #groupby's key must be a block, got an int",
        ),
        (
            'Itertools.count("a")',
            "TypeError: #count's start must be a number, got a str",
        ),
        (
            'Itertools.count(1, "a")',
            "TypeError: #count's step must be a number, got a str",
        ),
        (
            'Itertools.combinations([1], "a")',
            "TypeError: #combinations's r must be an int, got a str",
        ),
        (
            "Itertools.combinations([1, 2], -1)",
            "ValueError: r cannot be negative",
        ),
        (
            "Itertools.combinations_with_replacement([1, 2], -1)",
            "ValueError: r cannot be negative",
        ),
        ("Itertools.permutations([1, 2], -1)", "ValueError: r must be non-negative"),
        (
            "Itertools.product([1], repeat=-1)",
            "ValueError: repeat argument cannot be negative",
        ),
        ("Itertools.batched([1], 0)", "ValueError: n must be at least one"),
        (
            "list(Itertools.batched([1, 2, 3], 2, strict=True))",
            "ValueError: batched is strict: the last batch is incomplete",
        ),
        ("Itertools.tee([1], -1)", "ValueError: n cannot be negative"),
        (
            "Itertools.islice([1], -1)",
            "ValueError: #islice's stop must be none or an int of at least 0",
        ),
        (
            "Itertools.islice([1], -1, 2)",
            "ValueError: #islice's start must be none or an int of at least 0",
        ),
        (
            "Itertools.islice([1], 0, 1, 0)",
            "ValueError: #islice's step must be none or an int of at least 1",
        ),
        (
            "Itertools.islice([1])",
            "TypeError: #islice takes a collection and a stop, or a start, a stop "
            "and an optional step — write Itertools.islice(xs, 5)",
        ),
        (
            "list(Itertools.starmap(lambda a: a, [1]))",
            "TypeError: #starmap expects a collection of collections, "
            "got an int among them",
        ),
        (
            "Itertools.groupby([1]).next().at(1).class_()()",
            "TypeError: grouper has no constructor — groupby answers one",
        ),
        (
            "Itertools.tee([1]).at(0).class_()()",
            "TypeError: tee has no constructor — Itertools.tee answers one",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poop_s_words(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)


def test_a_block_that_runs_off_an_iterator_is_reported() -> None:
    source = (
        "it = [1].iter()\nlist(Itertools.takewhile(lambda x: it.next(), [1, 2, 3]))"
    )
    assert (
        "RuntimeError: a block ran off the end of an iterator — "
        "ask #has_next before #next"
    ) in _refusal(source)


def test_a_strict_batched_leaves_its_source_s_value_error_alone() -> None:
    def fails(_item: Object) -> Int:
        raise ValueError("mine")

    with pytest.raises(ValueError, match="^mine$"):
        list(Itertools.batched(List(Int(1)).map(fails), Int(2), strict=true))


def test_a_count_and_a_repeat_print_what_is_still_to_come(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The element `has_next` looked at has not been taken.
    source = (
        "c = Itertools.count(3, 2)\nc.has_next()\nc.print()\nc.next()\nc.print()\n"
        'r = Itertools.repeat("a", 2)\nr.has_next()\nr.print()\n'
        "r.next()\nr.print()\n"
        "e = Itertools.repeat(1)\ne.has_next()\ne.print()\n"
    )
    assert _printed(source, capsys).splitlines() == [
        "count(3, 2)",
        "count(5, 2)",
        "repeat('a', 2)",
        "repeat('a', 1)",
        "repeat(1)",
    ]
