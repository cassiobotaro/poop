import functools

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.functools_ import Functools

# The class-body tools and the dunder copiers, left out (ADR 129).
_UNMIRRORED = {
    "cached_property",
    "partialmethod",
    "singledispatchmethod",
    "total_ordering",
    "wraps",
    "update_wrapper",
    "WRAPPER_ASSIGNMENTS",
    "WRAPPER_UPDATES",
}


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


def test_functools_mirrors_every_name_it_does_not_leave_out() -> None:
    # A later Python's new name fails here rather than going unmirrored.
    mirrored = {name for name in vars(Functools) if is_message(name)}
    mirrored |= {"Placeholder"}
    assert mirrored == set(functools.__all__) - _UNMIRRORED


def test_functools_is_named_functools(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Functools.name().print()", capsys) == "Functools\n"


def test_functools_has_no_instances() -> None:
    assert (
        "TypeError: Functools has no instances — send its functions to the "
        "class, as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])"
    ) in _refusal("Functools()")


def test_functools_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Functools = 1")


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Functools.reduce(lambda a, b: a + b, [1, 2, 3])", "6"),
        ("Functools.reduce(lambda a, b: a + b, [], 5)", "5"),
        ("Functools.reduce(lambda a, b: a * b, (2, 3), 4)", "24"),
        ("Functools.reduce(lambda a, b: a + b, 'abc')", "abc"),
    ],
)
def test_reduce_folds_a_collection(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{printed}\n"


def test_partial_holds_its_first_arguments(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "p = Functools.partial(lambda a, b, c=0: a - b + c, 10, c=1)\n"
        "p(3).print()\n"
        "p.args.print()\n"
        "p.keywords.print()\n"
        "p.func.class_name().print()\n"
        "p.print()\n"
        "p.class_name().print()"
    )
    assert _printed(source, capsys) == "8\n10\n{'c': 1}\nblock\n<partial>\npartial\n"


def test_a_placeholder_leaves_a_hole(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "p = Functools.partial(lambda a, b: a - b, Functools.Placeholder, 10)\n"
        "p(3).print()\n"
        "p.args.at(0).print()\n"
        "Functools.Placeholder.class_name().print()\n"
        "Functools.Placeholder.is_identical(Functools.Placeholder.class_()()).print()"
    )
    assert _printed(source, capsys) == "-7\nPlaceholder\nPlaceholderType\nTrue\n"


def test_cmp_to_key_sorts_by_a_comparison(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "key = Functools.cmp_to_key(lambda a, b: b - a)\n"
        "[3, 1, 2].sorted(key=key).print()\n"
        "key(1).obj.print()\n"
        "key(1).class_name().print()\n"
        "(key(1) < key(2)).print()\n"
        "(key(1) <= key(1)).print()\n"
        "(key(1) > key(2)).print()\n"
        "(key(1) >= key(2)).print()\n"
        "(key(1) == key(1)).print()\n"
        "key(1).print()"
    )
    assert _printed(source, capsys) == (
        "3 2 1\n1\nKeyWrapper\nFalse\nTrue\nTrue\nTrue\nTrue\n<KeyWrapper>\n"
    )


def test_cache_keeps_a_blocks_answers(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "fib = Functools.cache(lambda n: (n < 2).if_true_if_false("
        "lambda: n, lambda: fib(n - 1) + fib(n - 2)))\n"
        "fib(30).print()\n"
        "info = fib.cache_info()\n"
        "info.print()\n"
        "info.hits.print()\n"
        "info.misses.print()\n"
        "info.maxsize.print()\n"
        "info.currsize.print()\n"
        "fib.cache_parameters().print()\n"
        "fib.cache_clear().print()\n"
        "fib.cache_info().currsize.print()\n"
        "fib.print()\n"
        "fib.class_name().print()"
    )
    assert _printed(source, capsys) == (
        "832040\n"
        "CacheInfo(hits=28, misses=31, maxsize=None, currsize=31)\n"
        "28\n31\nNone\n31\n"
        "{'maxsize': None, 'typed': False}\n"
        "None\n0\n<lru_cache_wrapper>\nlru_cache_wrapper\n"
    )


@pytest.mark.parametrize(
    ("send", "printed"),
    [
        ("Functools.lru_cache(lambda x: x * 2)(4)", "8"),
        ("Functools.lru_cache()(lambda x: x * 2)(4)", "8"),
        ("Functools.lru_cache(maxsize=2)(lambda x: x).cache_info().maxsize", "2"),
        ("Functools.lru_cache(-1)(lambda x: x).cache_info().maxsize", "0"),
        ("Functools.lru_cache(None)(lambda x: x).cache_info().maxsize", "None"),
        (
            "Functools.lru_cache(typed=True)(lambda x: x).cache_parameters()",
            "{'maxsize': 128, 'typed': True}",
        ),
        ("Functools.lru_cache(2)", "<block>"),
    ],
)
def test_lru_cache_takes_a_block_or_its_parameters(
    send: str, printed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.print()", capsys) == f"{printed}\n"


def test_singledispatch_runs_the_block_for_the_class(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "describe = Functools.singledispatch(lambda x: 'something')\n"
        "describe.register(int, lambda x: 'an int')\n"
        "describe.register(str)(lambda x: 'a str')\n"
        "class Point(Object):\n"
        "    pass\n"
        "describe.register(Point, lambda p: 'a point')\n"
        "describe(1).print()\n"
        "describe('a').print()\n"
        "describe(1.5).print()\n"
        "describe(Point()).print()\n"
        "describe.dispatch(int)(0).print()\n"
        "describe.registry.len().print()\n"
        "describe.print()\n"
        "describe.class_name().print()"
    )
    assert _printed(source, capsys) == (
        "an int\na str\nsomething\na point\nan int\n4\n<singledispatch>\nsingledispatch\n"
    )


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        (
            "Functools.reduce(lambda a, b: a, [])",
            "TypeError: #reduce of an empty collection needs an initial value",
        ),
        ("Functools.reduce(1, [1])", "TypeError: #reduce expects a block"),
        (
            "Functools.reduce(lambda a, b: a, 1)",
            "TypeError: #reduce expects a collection",
        ),
        ("Functools.partial(1)", "TypeError: #partial expects a block"),
        (
            "Functools.partial(lambda a: a, Functools.Placeholder)",
            "TypeError: trailing Placeholders are not allowed",
        ),
        (
            "Functools.partial(lambda a: a, a=Functools.Placeholder)",
            "TypeError: Placeholder cannot be passed as a keyword argument",
        ),
        (
            "Functools.partial(lambda a, b: a, Functools.Placeholder, 1)()",
            "TypeError: partial expects an argument for every Placeholder",
        ),
        ("Functools.partial(lambda: 1)(1)", "block expects 0 arguments, got 1"),
        ("Functools.cmp_to_key(1)", "TypeError: #cmp_to_key expects a block"),
        (
            "k = Functools.cmp_to_key(lambda a, b: 'x')\nk(1) < k(2)",
            "TypeError: #cmp_to_key's block must answer an int, got a str",
        ),
        (
            "Functools.cmp_to_key(lambda a, b: 0)(1) < 1",
            "TypeError: KeyWrapper compares with a KeyWrapper, got an int",
        ),
        (
            "Functools.cmp_to_key(lambda a, b: 0)(1).hash()",
            "KeyWrapper cannot be hashed",
        ),
        ("Functools.cache(1)", "TypeError: #cache expects a block"),
        ("Functools.cache(lambda x: x)([1])", "TypeError: list cannot be hashed"),
        (
            "Functools.lru_cache('a')",
            "TypeError: #lru_cache's maxsize must be an int, none or a block, got a str",
        ),
        ("Functools.lru_cache(int)", "#lru_cache's maxsize must be an int"),
        ("Functools.lru_cache(2)(1)", "TypeError: #lru_cache expects a block"),
        (
            "Functools.cache(lambda x: x).class_()(1)",
            "TypeError: lru_cache_wrapper has no constructor — "
            "Functools.lru_cache answers one",
        ),
        ("Functools.singledispatch(1)", "TypeError: #singledispatch expects a block"),
        (
            "Functools.singledispatch(lambda x: x)()",
            "TypeError: singledispatch dispatches on its first argument, got none",
        ),
        (
            "Functools.singledispatch(lambda x: x).register(1, lambda x: x)",
            "TypeError: #register expects a class, got an int",
        ),
        (
            "Functools.singledispatch(lambda x: x).register((int,), lambda x: x)",
            "TypeError: #register expects a class, got a tuple",
        ),
        (
            "Functools.singledispatch(lambda x: x).register(int, 1)",
            "TypeError: #register expects a block",
        ),
        (
            "Functools.singledispatch(lambda x: x).dispatch((int,))",
            "TypeError: #dispatch expects a class, got a tuple",
        ),
        (
            "Functools.singledispatch(lambda x: x).class_()()",
            "TypeError: singledispatch has no constructor — "
            "Functools.singledispatch answers one",
        ),
    ],
)
def test_a_wrong_argument_is_refused_in_poops_words(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)
