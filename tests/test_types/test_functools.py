import functools
lazy from collections.abc import Callable

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.functools_ import Functools

# Every name, since a decorator is any expression (ADR 259).
_UNMIRRORED: set[str] = set()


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
    assert (
        _printed(source, capsys)
        == "8\n10\n{'c': 1}\nblock\nfunctools.partial(<block>, 10, c=1)\npartial\n"
    )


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


def test_a_cached_method_binds_its_receiver(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class C:
    def __init__(self):
        self.calls = []
    @Functools.cache
    def slow(self, n):
        self.calls.append(n)
        return n + 1
    @Functools.lru_cache(maxsize=2)
    def bounded(self, n):
        return n * 2
c = C()
c.slow(2).print()
c.slow(2).print()
c.calls.len().print()
c.bounded(4).print()
C.slow.cache_info().hits.print()
"""
    assert _printed(source, capsys) == "3\n3\n1\n8\n1\n"


def test_a_single_dispatch_function_in_a_class_dispatches_on_the_receiver(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class C:
    @Functools.singledispatch
    def kind(self):
        return "C"
c = C()
c.kind().print()
"""
    assert _printed(source, capsys) == "C\n"


def test_a_cached_property_runs_once(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Circle:
    def __init__(self, r):
        self.r = r
    @Functools.cached_property
    def area(self):
        "computed".print()
        return self.r * self.r * 3
c = Circle(2)
c.area.print()
c.area.print()
"""
    assert _printed(source, capsys) == "computed\n12\n12\n"


def test_a_single_dispatch_method_dispatches_on_its_argument(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class Show:
    @Functools.singledispatchmethod
    def show(self, arg):
        return "thing"
    @show.register(int)
    def _(self, arg):
        return "int " + str(arg)
    show.register(str, lambda self, arg: "str " + arg)
s = Show()
s.show(1).print()
s.show("a").print()
s.show(1.5).print()
Show.show.repr().print()
Try(lambda: Functools.singledispatchmethod(lambda self, a: 1).register(5)).except_(
    TypeError, lambda e: e.message().print()
).run()
"""
    assert _printed(source, capsys) == (
        "int 1\nstr a\nthing\n<block>\n#register expects a class, got an int\n"
    )


def test_register_reads_the_class_off_the_first_annotated_parameter(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Python's `register(func)` form: the implementation comes in place of the
    # class, and the class is its first annotated parameter's (ADR 293).
    source = """
class Show:
    @Functools.singledispatchmethod
    def show(self, arg):
        return "thing"
    @show.register
    def show_int(self, arg: int):
        return "int"
    @show.register
    def show_str(self, arg: str) -> str:
        return "str"
    @Functools.singledispatch
    def kind(x):
        return "thing"
    @kind.register
    def _(x: list):
        return "list"
s = Show()
s.show(1).print()
s.show("a").print()
s.show(1.5).print()
Show.kind([1]).print()
Show.kind(2).print()
"""
    assert _printed(source, capsys) == "int\nstr\nthing\nlist\nthing\n"


@pytest.mark.parametrize("method", [True, False])
def test_register_refuses_an_implementation_with_no_annotation(method: bool) -> None:
    from poop.types import mirrors  # noqa: PLC0415 — the class the refusal raises
    from poop.types.functools_ import SingleDispatchMethod  # noqa: PLC0415 — the class itself

    def bare(self, arg):
        return self, arg

    dispatcher = (
        SingleDispatchMethod(lambda self, x: x)
        if method
        else Functools.singledispatch(lambda x: x)
    )
    with pytest.raises(
        mirrors.TypeError,
        match=(
            r"#register expects a class, or a method whose first parameter is "
            r"annotated with one, as in def show_int\(self, x: int\) — bare has no "
            r"annotation"
        ),
    ):
        dispatcher.register(bare)


def _union(arg: int | str) -> object:
    return arg


def _later(arg: Nowhere) -> object:  # noqa: F821  # ty: ignore[unresolved-reference] — a name nothing defines
    return arg


@pytest.mark.parametrize("implementation", [_union, _later])
def test_register_refuses_an_annotation_that_is_not_one_class(
    implementation: Callable[[object], object],
) -> None:
    from poop.types import mirrors  # noqa: PLC0415 — the class the refusal raises

    with pytest.raises(mirrors.TypeError, match="annotation is not one class"):
        Functools.singledispatch(lambda x: x).register(implementation)


def test_a_partial_method_fixes_arguments(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
class Cell:
    def __init__(self):
        self.alive = False
    def set_state(self, state):
        self.alive = state
    set_alive = Functools.partialmethod(set_state, True)
c = Cell()
c.set_alive()
c.alive.print()
"""
    assert _printed(source, capsys) == "True\n"


def test_total_ordering_fills_in_the_comparisons(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
@Functools.total_ordering
class V:
    def __init__(self, n):
        self.n = n
    def __lt__(self, other):
        return self.n < other.n
    def __eq__(self, other):
        return self.n == other.n
(V(1) <= V(2)).print()
(V(3) >= V(2)).print()
(V(1) > V(2)).print()
(V(1) <= V(1)).repr().print()
class Bare:
    pass
Try(lambda: Functools.total_ordering(Bare)).except_(
    ValueError, lambda e: e.message().print()
).run()
"""
    assert _printed(source, capsys) == (
        "True\nTrue\nFalse\nTrue\n"
        "#total_ordering needs the class to define one ordering comparison: "
        "<, <=, > or >=\n"
    )


def test_total_ordering_passes_on_a_comparison_the_class_declines() -> None:
    # A comparison a POOP type declines answers `NotImplemented`, which a
    # program cannot spell: the written one passes it on for the other side.
    from poop.types.functools_ import _booleaned  # noqa: PLC0415 — the helper itself

    assert _booleaned(lambda _a, _b: NotImplemented)(1, 2) is NotImplemented


def test_wraps_hands_the_wrapper_the_wrapped_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
class W:
    def deco(self, f):
        return Functools.wraps(f)(lambda *args: f(*args) * 2)
    def g(self, x):
        return x
w = W()
w.deco(w.g)(5).print()
Functools.update_wrapper(lambda: 1, w.g, ["__doc__"], []).print()
Functools.WRAPPER_UPDATES.repr().print()
"""
    assert _printed(source, capsys) == "10\n<block>\n('__dict__',)\n"


@pytest.mark.parametrize("message", ["register", "dispatch"])
def test_a_tuple_of_classes_is_not_one_class_to_dispatch_on(message: str) -> None:
    # `a_class` takes a tuple, as `is_instance` does; a dispatcher wants one
    # class, and says so.
    from poop.types import mirrors  # noqa: PLC0415 — the class the refusal raises
    from poop.types.int import Int  # noqa: PLC0415 — a class to dispatch on

    dispatcher = Functools.singledispatch(lambda x: x)
    with pytest.raises(mirrors.TypeError, match=f"#{message} expects a class"):
        getattr(dispatcher, message)((Int,))


def test_a_single_dispatch_method_wants_one_class_too() -> None:
    from poop.types import mirrors  # noqa: PLC0415 — the class the refusal raises
    from poop.types.functools_ import SingleDispatchMethod  # noqa: PLC0415 — the class itself
    from poop.types.int import Int  # noqa: PLC0415 — a class to dispatch on

    with pytest.raises(mirrors.TypeError, match="#total_ordering expects a class"):
        Functools.total_ordering((Int,))
    method = SingleDispatchMethod(lambda self, x: x)
    with pytest.raises(mirrors.TypeError, match="#register expects a class"):
        method.register((Int,))
    assert str(method) == "<singledispatchmethod>"
