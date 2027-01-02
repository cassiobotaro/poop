import random

import pytest

from poop.errors import ExecutionError, ValidationError
from poop.interpreter import Interpreter
from poop.types._selectors import is_message
from poop.types.random_ import Random


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source)
    return capsys.readouterr().out


def _refusal(source: str) -> str:
    with pytest.raises(ExecutionError) as exc_info:
        Interpreter().run_source(source)
    return str(exc_info.value)


# `random`'s names that `Random` leaves out: its command-line entry point, and
# the constants its distributions use internally, which it does not document.
_UNMIRRORED = {
    "main",
    "BPF",
    "LOG4",
    "NV_MAGICCONST",
    "RECIP_BPF",
    "SG_MAGICCONST",
    "TWOPI",
}


def test_random_mirrors_every_documented_name_of_the_random_module() -> None:
    # A later Python's new function fails here rather than going unmirrored.
    mirrored = {name for name in vars(Random) if is_message(name)}
    expected = {name for name in dir(random) if is_message(name)} - _UNMIRRORED
    assert mirrored == expected


def test_random_is_named_random(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("Random.name().print()", capsys) == "Random\n"


def test_random_has_no_instances() -> None:
    assert (
        "TypeError: Random has no instances — send its functions to the class, "
        "as in Random.randint(1, 6)"
    ) in _refusal("Random(42)")


def test_random_cannot_be_shadowed() -> None:
    with pytest.raises(ValidationError):
        Interpreter().run_source("Random = 1")


@pytest.mark.parametrize(
    ("send", "kind"),
    [
        ("Random.random()", "float"),
        ("Random.uniform(1, 2)", "float"),
        ("Random.triangular()", "float"),
        ("Random.triangular(0, 10, 5)", "float"),
        ("Random.randint(1, 6)", "int"),
        ("Random.randrange(10)", "int"),
        ("Random.randrange(0, 10, 2)", "int"),
        ("Random.getrandbits(8)", "int"),
        ("Random.randbytes(4)", "bytes"),
        ("Random.binomialvariate()", "int"),
        ("Random.binomialvariate(10, 0.5)", "int"),
        ("Random.betavariate(2, 3)", "float"),
        ("Random.expovariate()", "float"),
        ("Random.gammavariate(2, 3)", "float"),
        ("Random.gauss()", "float"),
        ("Random.lognormvariate(0, 1)", "float"),
        ("Random.normalvariate(mu=1, sigma=2)", "float"),
        ("Random.vonmisesvariate(0, 1)", "float"),
        ("Random.paretovariate(2)", "float"),
        ("Random.weibullvariate(1, 2)", "float"),
        ("Random.getstate()", "tuple"),
        ("Random.seed(1)", "NoneType"),
        ("Random.sample([1, 2, 3], 2)", "list"),
        ("Random.choices([1, 2, 3])", "list"),
    ],
)
def test_each_function_answers_a_poop_value(
    send: str, kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{send}.class_name().print()", capsys) == f"{kind}\n"


def test_a_die_roll_stays_in_its_bounds(capsys: pytest.CaptureFixture[str]) -> None:
    source = "set(range(200).map(lambda _: Random.randint(1, 6))).sorted().print()"
    assert _printed(source, capsys) == "1 2 3 4 5 6\n"


def test_the_same_seed_answers_the_same_draws(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
Random.seed(42)
a = list(range(3).map(lambda _: Random.randint(1, 100)))
Random.seed(42)
b = list(range(3).map(lambda _: Random.randint(1, 100)))
(a == b).print()
"""
    assert _printed(source, capsys) == "True\n"


@pytest.mark.parametrize("seed", ["None", "1", "1.5", "True", '"s"', 'b"s"'])
def test_seed_takes_the_kinds_python_takes(
    seed: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"Random.seed({seed}).print()", capsys) == "None\n"


def test_seeding_leaves_pythons_generator_alone() -> None:
    state = random.getstate()
    Interpreter().run_source("Random.seed(7)\nRandom.random()")
    assert random.getstate() == state


def test_getstate_and_setstate_round_trip(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
s = Random.getstate()
a = Random.random()
Random.setstate(s)
(a == Random.random()).print()
"""
    assert _printed(source, capsys) == "True\n"


def test_choice_answers_the_element_held(capsys: pytest.CaptureFixture[str]) -> None:
    source = "box = [1]\nRandom.choice([box]).is_identical(box).print()"
    assert _printed(source, capsys) == "True\n"


@pytest.mark.parametrize(
    ("population", "answer"),
    [
        ('"a"', "a\nstr"),
        ('b"a"', "97\nint"),
        ('bytearray(b"a")', "97\nint"),
        ("range(5, 6)", "5\nint"),
        ("(7,)", "7\nint"),
    ],
)
def test_choice_draws_from_every_sequence(
    population: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"x = Random.choice({population})\nx.print()\nx.class_name().print()"
    assert _printed(source, capsys) == f"{answer}\n"


def test_choice_reads_a_huge_range_without_building_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = "Random.choice(range(10 ** 12)).class_name().print()"
    assert _printed(source, capsys) == "int\n"


def test_sample_over_a_range(capsys: pytest.CaptureFixture[str]) -> None:
    source = "Random.sample(range(10), 3).len().print()"
    assert _printed(source, capsys) == "3\n"


def test_sample_with_counts(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Random.sample(["a", "b"], 3, counts=[0, 3]).print()'
    assert _printed(source, capsys) == "b b b\n"


def test_choices_with_weights(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Random.choices(["a", "b"], [0, 1], k=3).print()'
    assert _printed(source, capsys) == "b b b\n"


def test_choices_with_cumulative_weights(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'Random.choices(["a", "b"], cum_weights=[0, 1], k=2).print()'
    assert _printed(source, capsys) == "b b\n"


def test_shuffle_reorders_a_list_in_place(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
xs = list(range(20))
Random.shuffle(xs).print()
(xs.sorted() == list(range(20))).print()
"""
    assert _printed(source, capsys) == "None\nTrue\n"


def test_shuffle_reorders_a_bytearray(capsys: pytest.CaptureFixture[str]) -> None:
    source = 'b = bytearray(b"abc")\nRandom.shuffle(b)\nb.len().print()'
    assert _printed(source, capsys) == "3\n"


@pytest.mark.parametrize(
    ("send", "refusal"),
    [
        (
            "Random.seed([1])",
            "TypeError: #seed expects none, an int, a float, a str, a bytes "
            "or a bytearray, got a list",
        ),
        ("Random.choice({1, 2})", "TypeError: #choice expects a sequence, got a set"),
        (
            "Random.sample({1: 2}, 1)",
            "TypeError: #sample expects a sequence, got a dict",
        ),
        ("Random.choice([])", "IndexError: Cannot choose from an empty sequence"),
        (
            "Random.shuffle((1, 2))",
            "TypeError: #shuffle expects a sequence that can change, got a tuple",
        ),
        (
            "Random.randint(1.5, 6)",
            "TypeError: #randint's a must be an int, got a float",
        ),
        ("Random.randint(5, 4)", "ValueError: #randint's range is empty: 5 to 4"),
        (
            "Random.randrange(0, 10, 0)",
            "ValueError: #randrange's step must not be zero",
        ),
        ("Random.randrange(0)", "ValueError: #randrange's range is empty: stop 0"),
        (
            "Random.randrange(5, 1)",
            "ValueError: #randrange's range is empty: start 5, stop 1, step 1",
        ),
        (
            "Random.sample([1, 2], 3)",
            "ValueError: Sample larger than population or is negative",
        ),
        ("Random.setstate([1])", "TypeError: #setstate expects a tuple, got a list"),
        (
            "Random.setstate((1, 2))",
            "ValueError: #setstate expects a state that #getstate answered",
        ),
        (
            "Random.uniform('a', 1)",
            "TypeError: #uniform expects a real number, got a str",
        ),
        (
            "Random.getrandbits(-1)",
            "ValueError: #getrandbits's k must be non-negative, got -1",
        ),
        (
            "Random.randbytes(-1)",
            "ValueError: #randbytes's n must be non-negative, got -1",
        ),
        ("Random.choices([1], [1, 2])", "ValueError: The number of weights"),
        ("Random.expovariate(0)", "ZeroDivisionError:"),
    ],
)
def test_refusals(send: str, refusal: str) -> None:
    assert refusal in _refusal(send)


def test_a_refusal_is_caught_as_its_mirror(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "Try(lambda: Random.choice([]))"
        ".except_(IndexError, lambda e: e.message().print()).run()"
    )
    assert _printed(source, capsys) == "Cannot choose from an empty sequence\n"


# `Random.Random` and `Random.SystemRandom`, generators a program holds (ADR 295).


def test_a_generator_draws_what_python_s_draws_from_the_same_seed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    native = random.Random(7)  # noqa: S311 — the generator POOP's is held to
    expected = (native.random(), native.randint(1, 100), native.choice("abc"))
    source = """
r = Random.Random(7)
r.random().print()
r.randint(1, 100).print()
r.choice("abc").print()
"""
    assert _printed(source, capsys) == "".join(f"{value}\n" for value in expected)


def test_a_generator_keeps_its_own_state(capsys: pytest.CaptureFixture[str]) -> None:
    source = """
a = Random.Random(1)
b = Random.Random(1)
Random.seed(99)
Random.random()
(a.random() == b.random()).print()
a.seed(5)
state = a.getstate()
first = a.random()
a.setstate(state)
(a.random() == first).print()
a.class_name().print()
Random.Random.print()
"""
    assert _printed(source, capsys) == "True\nTrue\nRandom\nRandom\n"


def test_a_system_generator_draws_and_has_no_state(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = """
s = Random.SystemRandom()
s.randint(4, 4).print()
s.seed(3).print()
s.class_name().print()
Try(lambda: s.getstate()).except_(NotImplementedError, lambda e: e.message().print()).run()
Try(lambda: s.setstate((1, 2))).except_(NotImplementedError, lambda e: e.message().print()).run()
Random.SystemRandom.is_subclass(Random.Random).print()
"""
    assert _printed(source, capsys) == (
        "4\nNone\nSystemRandom\n"
        "System entropy source does not have state.\n"
        "System entropy source does not have state.\n"
        "True\n"
    )


def test_a_generator_refuses_a_seed_of_the_wrong_kind() -> None:
    assert "TypeError: #seed expects" in _refusal("Random.Random([1])")


def test_a_program_subclasses_a_generator(capsys: pytest.CaptureFixture[str]) -> None:
    native = random.Random(3)  # noqa: S311 — the generator POOP's is held to
    source = """
class Dice(Random.Random):
    def roll(self):
        return self.randint(1, 6)
class Coin(Random.SystemRandom):
    def heads(self):
        return self.randint(1, 1)
Dice(3).roll().print()
Coin().heads().print()
"""
    assert _printed(source, capsys) == f"{native.randint(1, 6)}\n1\n"


def test_randrange_takes_a_step_only_with_a_stop() -> None:
    assert "takes a step other than 1 only beside a stop" in _refusal(
        "Random.randrange(1000, step=100)"
    )


def test_what_random_sends_itself_reaches_sample_and_binomialvariate(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class Told(Random.Random):\n"
        "    def sample(self, population, k, *, counts=None):\n"
        "        [population, k, counts].repr().print()\n"
        "        return super().sample(population, k, counts=counts)\n"
        "    def binomialvariate(self, n=1, p=0.5):\n"
        "        n.print()\n"
        "        return super().binomialvariate(n, p)\n"
        "t = Told(3)\n"
        "t.sample([7, 8], 2, counts=[2, 2]).print()\n"
        "t.binomialvariate(20, 0.9).print()\n"
    )
    native = random.Random(3)  # noqa: S311
    drawn = native.sample([7, 8], 2, counts=[2, 2])
    assert _printed(source, capsys) == (
        "[[7, 8], 2, [2, 2]]\n[range(0, 4), 2, None]\n"
        f"{drawn[0]} {drawn[1]}\n20\n20\n{native.binomialvariate(20, 0.9)}\n"
    )
